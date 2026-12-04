#!/usr/bin/env python3
"""Forensic gap probe for generated verification documents.

Measures the artifacts that document-review systems actually key on, instead of
eyeballing layout. Run:

    python tools/forensic_gap.py one-verify-tool/test_output

Every metric prints a verdict band so the output doubles as a checklist.
"""

from __future__ import annotations

import io
import json
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

PNG_SIG = b"\x89PNG\r\n\x1a\n"


# --------------------------------------------------------------- PNG chunks --
def png_chunks(data: bytes) -> list[tuple[str, int]]:
    out: list[tuple[str, int]] = []
    if not data.startswith(PNG_SIG):
        return out
    i = 8
    while i + 8 <= len(data):
        (length,) = int.from_bytes(data[i : i + 4], "big"),
        ctype = data[i + 4 : i + 8].decode("latin-1")
        out.append((ctype, length))
        i += 12 + length
        if ctype == "IEND":
            break
    return out


def png_text_chunks(data: bytes) -> dict[str, str]:
    text: dict[str, str] = {}
    if not data.startswith(PNG_SIG):
        return text
    i = 8
    while i + 8 <= len(data):
        (length,) = (int.from_bytes(data[i : i + 4], "big"),)
        ctype = data[i + 4 : i + 8].decode("latin-1")
        payload = data[i + 8 : i + 8 + length]
        if ctype == "tEXt":
            k, _, v = payload.partition(b"\x00")
            text[k.decode("latin-1", "replace")] = v.decode("latin-1", "replace")
        elif ctype == "iTXt":
            k, _, rest = payload.partition(b"\x00")
            text[k.decode("latin-1", "replace")] = "<iTXt>"
        i += 12 + length
        if ctype == "IEND":
            break
    return text


def png_phys_dpi(data: bytes) -> tuple[float, float] | None:
    if not data.startswith(PNG_SIG):
        return None
    i = 8
    while i + 8 <= len(data):
        (length,) = (int.from_bytes(data[i : i + 4], "big"),)
        ctype = data[i + 4 : i + 8]
        if ctype == b"pHYs" and length == 9:
            x, y, unit = np.frombuffer(data[i + 8 : i + 17], dtype=">u4")[0], \
                np.frombuffer(data[i + 12 : i + 16], dtype=">u4")[0], data[i + 16]
            if unit == 1:
                return (x * 0.0254, y * 0.0254)
            return (x, y)
        i += 12 + length
    return None


# ------------------------------------------------------------------- metrics --
def block_grid(arr: np.ndarray, block: int = 16) -> tuple[int, int]:
    h, w = arr.shape[:2]
    return h // block, w // block


def ela_blocks(img: Image.Image, quality: int = 90) -> np.ndarray:
    """Error Level Analysis: recompress at fixed quality, measure residual."""
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=quality)
    buf.seek(0)
    re = Image.open(buf).convert("RGB")
    a = np.asarray(img.convert("RGB"), dtype=np.int16)
    b = np.asarray(re, dtype=np.int16)
    return np.abs(a - b).max(axis=2)


def local_noise(img: Image.Image, block: int = 32) -> tuple[float, float, float]:
    """Per-block high-pass sigma. Returns (mean, min, max) across blocks."""
    g = np.asarray(img.convert("L"), dtype=np.float64)
    f = g[1:-1, 1:-1]
    lap = f * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    h, w = lap.shape
    bh, bw = block_grid(lap, block)
    if bh == 0 or bw == 0:
        return (float(lap.std()), 0.0, 0.0)
    blocks = lap[: bh * block, : bw * block].reshape(bh, block, bw, block)
    sig = blocks.std(axis=(1, 3))
    return (float(sig.mean()), float(sig.min()), float(sig.max()))


def flat_area_ratio(img: Image.Image) -> float:
    """Fraction of 8x8 blocks that are essentially uniform -> gives away a render."""
    g = np.asarray(img.convert("L"), dtype=np.float64)
    bh, bw = block_grid(g, 8)
    if bh == 0 or bw == 0:
        return 0.0
    blocks = g[: bh * 8, : bw * 8].reshape(bh, 8, bw, 8)
    return float((blocks.std(axis=(1, 3)) < 1.0).mean())


def edge_energy_profile(img: Image.Image, bands: int = 8) -> list[float]:
    """Laplacian variance per horizontal band; a real photo is roughly uniform."""
    g = np.asarray(img.convert("L"), dtype=np.float64)
    lap = np.abs(g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1]
                 - g[1:-1, :-2] - g[1:-1, 2:])
    h = lap.shape[0] // bands
    return [round(float(lap[i * h : (i + 1) * h].var()), 2) for i in range(bands)]


def sat_pixels(img: Image.Image) -> float:
    """Fraction of pixels with meaningful chroma - ink is rarely pure."""
    a = np.asarray(img.convert("RGB"), dtype=np.int16)
    sat = a.max(axis=2) - a.min(axis=2)
    return float((sat > 40).mean())


def unique_colors(img: Image.Image) -> int:
    small = img.convert("RGB").resize((480, 680), Image.NEAREST)
    return len({tuple(p) for p in np.asarray(small).reshape(-1, 3)[::7]})


# ------------------------------------------------------------------- analysis --
def analyse_image(path: Path) -> dict:
    data = path.read_bytes()
    img = Image.open(io.BytesIO(data))
    img.load()
    e = ela_blocks(img)
    nmean, nmin, nmax = local_noise(img)
    return {
        "file": path.name,
        "bytes": len(data),
        "format": img.format,
        "mode": img.mode,
        "size": img.size,
        "png_chunks": png_chunks(data),
        "png_text": png_text_chunks(data),
        "dpi": png_phys_dpi(data),
        "icc_present": any(c == "iCCP" for c, _ in png_chunks(data)),
        "exif_present": "exif" in img.info,
        "ela_mean": round(float(e.mean()), 2),
        "ela_p99": round(float(np.percentile(e, 99)), 1),
        "noise_sigma_mean": round(nmean, 2),
        "noise_sigma_min": round(nmin, 2),
        "noise_sigma_max": round(nmax, 2),
        "flat_block_ratio": round(flat_area_ratio(img), 3),
        "edge_bands": edge_energy_profile(img),
        "sat_fraction": round(sat_pixels(img), 4),
        "unique_colors_sampled": unique_colors(img),
    }


def analyse_pdf(path: Path) -> dict:
    data = path.read_bytes()
    info = {"file": path.name, "bytes": len(data)}
    for key in (b"Producer", b"Creator", b"CreationDate", b"ModDate", b"Author",
                b"Title", b"Skia", b"Chromium", b"Heading", b"HeadlessChrome"):
        info[key.decode()] = data.count(key)
    # crude producer string extraction
    import re

    for key in (b"/Producer", b"/Creator", b"/CreationDate"):
        m = re.search(re.escape(key) + rb"\s*\(([^)]{0,120})\)", data)
        info[key.decode().lstrip("/") + "_value"] = (
            m.group(1).decode("latin-1", "replace") if m else None
        )
    fonts = sorted({m.decode("latin-1") for m in
                    re.findall(rb"/BaseFont\s*/([A-Za-z0-9+#\-,._]{2,60})", data)})
    info["fonts"] = fonts
    info["image_xobjects"] = len(re.findall(rb"/Subtype\s*/Image", data))
    info["has_dctdecode"] = b"DCTDecode" in data
    info["has_xrefstream"] = b"/XRef" in data
    return info


def main(argv: list[str]) -> int:
    root = Path(argv[1] if len(argv) > 1 else "one-verify-tool/test_output")
    files = sorted(p for p in root.rglob("*") if p.suffix.lower() in
                   {".png", ".jpg", ".jpeg", ".pdf"})
    if not files:
        print(f"no candidate files under {root}")
        return 2

    report: dict[str, object] = {"root": str(root), "images": [], "pdfs": []}
    for p in files:
        try:
            if p.suffix.lower() == ".pdf":
                report["pdfs"].append(analyse_pdf(p))
            else:
                report["images"].append(analyse_image(p))
        except Exception as exc:  # noqa: BLE001
            report.setdefault("errors", []).append(f"{p.name}: {exc}")

    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
