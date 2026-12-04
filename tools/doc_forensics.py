#!/usr/bin/env python
"""doc_forensics.py — 文档准入侧取证特征提取器

用途：为 detection_engineering/sigma/forged_document_intake.yml 里的规则提供
可计算的特征，并给出真/假两类样本的分离度，用于规则标定（而非只看规则写得像不像）。

输出：每条样本一行特征 JSON + 一张"可否分离"的对照表。

用法：
    python tools/doc_forensics.py <file> [<file> ...]
    python tools/doc_forensics.py --pair <genuine> <synthetic>
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional

MAGIC = {
    b"\x89PNG\r\n\x1a\n": ("png", "image/png"),
    b"%PDF-": ("pdf", "application/pdf"),
    b"\xff\xd8\xff": ("jpg", "image/jpeg"),
}


def sniff_magic(blob: bytes) -> tuple[str, str]:
    for sig, (ext, mime) in MAGIC.items():
        if blob.startswith(sig):
            return ext, mime
    return "unknown", "application/octet-stream"


def png_features(path: Path) -> Dict[str, Any]:
    """不看像素也能拿到的容器级特征：chunk 种类、是否带采集元数据。"""
    from PIL import Image

    raw = path.read_bytes()
    # PNG chunk 名从第 8 字节起，每个 chunk: 4B len + 4B type + data + 4B crc
    chunks: List[str] = []
    i = 8
    while i + 8 <= len(raw):
        ln = int.from_bytes(raw[i:i + 4], "big")
        typ = raw[i + 4:i + 8].decode("latin-1", "replace")
        chunks.append(typ)
        i += 12 + ln
        if typ == "IEND":
            break

    im = Image.open(path)
    exif = im.getexif()
    return {
        "container": "png",
        "png_chunks": chunks,
        "has_pHYs_dpi": "pHYs" in chunks,
        "has_exif": len(exif) > 0 or "eXIf" in chunks,
        "has_iccp": "iCCP" in chunks,
        "size": im.size,
    }


def pdf_features(path: Path) -> Dict[str, Any]:
    out: Dict[str, Any] = {"container": "pdf"}
    try:
        from pypdf import PdfReader

        r = PdfReader(str(path))
        meta = r.metadata or {}
        out["producer"] = meta.get("/Producer")
        out["creator"] = meta.get("/Creator")
        out["creation_date"] = meta.get("/CreationDate")
        page = r.pages[0]
        out["page_box"] = [float(page.mediabox.width), float(page.mediabox.height)]

        fonts = []
        try:
            for _, f in (page.get("/Resources", {}).get("/Font", {}) or {}).items():
                fonts.append(str(f.get_object().get("/BaseFont")))
        except Exception:
            pass
        out["fonts"] = sorted(set(fonts))

        # 整页单图 → image XObject 计数
        n_img = 0
        for _, x in (page.get("/Resources", {}).get("/XObject", {}) or {}).items():
            try:
                if x.get_object().get("/Subtype") == "/Image":
                    n_img += 1
                    out["image_wh"] = [int(x.get_object().get("/Width", 0)),
                                       int(x.get_object().get("/Height", 0))]
            except Exception:
                pass
        out["image_xobject_count"] = n_img

        text = page.extract_text() or ""
        out["has_text_layer"] = len(text.strip()) > 40
        out["text_chars"] = len(text)
        out["notdef_count"] = text.count("\ufffd") + text.count("\u25a1")
    except Exception as exc:  # pypdf 缺页/加密等
        out["error"] = f"{type(exc).__name__}: {exc}"
    return out


def image_ink_features(path: Path) -> Dict[str, Any]:
    """印章/墨迹统计：颜色数、平块占比。用于"印章过于规整"规则。"""
    import numpy as np
    from PIL import Image

    im = Image.open(path).convert("RGB")
    a = np.asarray(im)
    small = np.asarray(im.resize((min(im.width, 700), min(im.height, 700))))
    packed = small.reshape(-1, 3)
    # 非白像素 = 墨迹；统计其不同颜色数
    nonwhite = packed[np.min(packed, axis=1) < 240]
    distinct = len({tuple(p) for p in nonwhite[:: max(1, len(nonwhite) // 20000)]}) if len(nonwhite) else 0
    # 平块占比：8x8 全同色块 / 总块
    h, w = a.shape[0] // 8 * 8, a.shape[1] // 8 * 8
    blocks = a[:h, :w].reshape(h // 8, 8, w // 8, 8, 3)
    flat = 0
    total = (h // 8) * (w // 8)
    for by in range(0, h // 8, max(1, (h // 8) // 60)):
        for bx in range(0, w // 8, max(1, (w // 8) // 60)):
            b = blocks[by, bx]
            if b.std() < 1.0:
                flat += 1
    sampled = len(range(0, h // 8, max(1, (h // 8) // 60))) * len(range(0, w // 8, max(1, (w // 8) // 60)))
    return {
        "distinct_ink_colors": distinct,
        "flat_block_ratio": round(flat / max(1, sampled), 3),
        "ink_pixel_ratio": round(float(len(nonwhite)) / max(1, len(packed)), 4),
    }


def analyse(path: Path) -> Dict[str, Any]:
    blob = path.read_bytes()
    ext, mime = sniff_magic(blob)
    declared = path.suffix.lower().lstrip(".")
    declared = "jpg" if declared == "jpeg" else declared
    feat: Dict[str, Any] = {
        "file": path.name,
        "bytes": len(blob),
        "declared_ext": declared,
        "magic_ext": ext,
        "ext_magic_match": declared == ext,
        "sha256_16": __import__("hashlib").sha256(blob).hexdigest()[:16],
    }
    if ext == "pdf":
        feat.update(pdf_features(path))
    elif ext == "png":
        feat.update(png_features(path))
        feat.update(image_ink_features(path))
    elif ext == "jpg":
        from PIL import Image
        im = Image.open(path)
        ex = im.getexif()
        feat.update({
            "container": "jpg",
            "has_exif": len(ex) > 0,
            "exif_make": ex.get(271), "exif_model": ex.get(272),
            "exif_software": ex.get(305), "exif_datetime": ex.get(306),
            "size": im.size,
        })
    return feat


def compare(pairs: List[tuple[Path, str]]) -> None:
    rows = [analyse(p) for p, _ in pairs]
    for p, kind in pairs:
        print(f"\n=== {kind}: {p.name}")
        f = analyse(p)
        print(json.dumps({k: v for k, v in f.items() if k != "png_chunks"}, ensure_ascii=False, indent=2))
        if f.get("png_chunks"):
            print("  png_chunks:", f["png_chunks"])

    print("\n=== 分离度对照（真件 vs 合成件）")
    keys = ["ext_magic_match", "producer", "creator", "image_xobject_count", "has_text_layer",
            "has_exif", "distinct_ink_colors", "flat_block_ratio"]
    for k in keys:
        vals = []
        for f in rows:
            vals.append(str(f.get(k)))
        flag = "  <-- 可分" if len(set(vals)) > 1 else ""
        print(f"  {k:24} " + " | ".join(f"{v:>22}" for v in vals) + flag)


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        raise SystemExit(2)
    if args[0] == "--pair" and len(args) >= 3:
        compare([(Path(args[1]), "GENUINE"), (Path(args[2]), "SYNTHETIC")])
    else:
        for a in args:
            print(json.dumps(analyse(Path(a)), ensure_ascii=False, indent=2))
