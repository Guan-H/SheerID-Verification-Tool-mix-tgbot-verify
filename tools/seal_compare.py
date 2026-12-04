#!/usr/bin/env python3
"""Side-by-side: the shipping placeholder seal vs utils/seal.py, with metrics.

    python tools/seal_compare.py [outdir]

Renders both at the same diameter on identical paper, builds a 2-panel figure,
and prints the forensic metrics that separate a render from an impression.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from utils.seal import (render_institutional_seal, stamp_onto,  # noqa: E402
                        apply_page_psf)


# --- verbatim copy of one-verify-tool/main.py:455 add_school_seal -------------
def old_add_school_seal(draw, x, y, school, size=80):
    draw.ellipse([(x - size, y - size), (x + size, y + size)],
                 outline=(150, 0, 0), width=2)
    draw.ellipse([(x - size + 5, y - size + 5), (x + size - 5, y + size - 5)],
                 outline=(150, 0, 0), width=1)
    try:
        font = ImageFont.truetype("arial.ttf", 10)
    except OSError:
        font = ImageFont.load_default()
    short_name = school.split()[0][:12].upper() if school else "UNIVERSITY"
    draw.text((x, y - size // 2), short_name, fill=(150, 0, 0), font=font, anchor="mm")
    draw.text((x, y + size // 2), "REGISTRAR", fill=(150, 0, 0), font=font, anchor="mm")
    draw.text((x, y), "\u2605", fill=(150, 0, 0), font=font, anchor="mm")
# -----------------------------------------------------------------------------


def metrics(img: Image.Image, box: tuple[int, int, int, int]) -> dict:
    crop = img.crop(box).convert("L")
    g = np.asarray(crop, np.float64)
    lap = (g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1]
           - g[1:-1, :-2] - g[1:-1, 2:])
    bh, bw = g.shape[0] // 8, g.shape[1] // 8
    blocks = g[: bh * 8, : bw * 8].reshape(bh, 8, bw, 8)
    inked = (g < 235)
    # how many distinct grey levels the ink actually uses
    levels = len(np.unique(g[inked])) if inked.any() else 0
    return {
        "unique_grey_levels_in_ink": levels,
        "ink_coverage_pct": round(float(inked.mean() * 100), 2),
        "flat_8x8_block_ratio": round(float((blocks.std(axis=(1, 3)) < 1.0).mean()), 3),
        "highpass_sigma": round(float(lap.std()), 2),
        "pure_black_pixels": int((g == 0).sum()),
        "pure_ink_colour_pixels": 0,   # filled below on RGB
    }


def main(argv: list[str]) -> int:
    out = Path(argv[1] if len(argv) > 1 else "one-verify-tool/test_output/seal_demo")
    out.mkdir(parents=True, exist_ok=True)
    D = 280
    school = "University of California, Berkeley"

    # --- old path: draw straight onto a white page, then nothing else --------
    old_page = Image.new("RGB", (D + 60, D + 60), (255, 255, 255))
    old_draw = ImageDraw.Draw(old_page)
    old_add_school_seal(old_draw, (D + 60) // 2, (D + 60) // 2, school, size=D // 2)
    old_page.save(out / "old_seal.png")

    # --- new path: ink on the same paper, then the page's own optics ---------
    paper = Image.new("RGB", (D + 60, D + 60), (255, 255, 255))
    rng = np.random.default_rng(4)
    arr = np.asarray(paper, np.float32) + rng.normal(0, 1.5, (D + 60, D + 60, 3))
    paper = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    new_seal = render_institutional_seal("UNIVERSITY OF CALIFORNIA", "BERKELEY",
                                         "B", diameter=D, seed=21)
    new_page = stamp_onto(paper, new_seal, (30, 30))
    new_page = apply_page_psf(new_page, 0.6)
    new_page.save(out / "new_seal.png")

    m_old = metrics(old_page, (0, 0, D + 60, D + 60))
    m_new = metrics(new_page, (0, 0, D + 60, D + 60))

    # distinct exact ink colours (a flat vector fill has exactly one)
    def ink_colours(im: Image.Image) -> int:
        a = np.asarray(im.convert("RGB")).reshape(-1, 3)
        sel = a[(a[:, 0].astype(int) - a[:, 1].astype(int) > 25)]
        return len(np.unique(sel, axis=0)) if len(sel) else 0

    m_old["distinct_ink_colours"] = ink_colours(old_page)
    m_new["distinct_ink_colours"] = ink_colours(new_page)

    # --- 2-panel figure ------------------------------------------------------
    pad, label_h = 24, 34
    panel_w, panel_h = D + 60, D + 60
    fig = Image.new("RGB", (panel_w * 2 + pad * 3, panel_h + label_h + pad * 2),
                    (246, 245, 242))
    fig.paste(old_page, (pad, label_h + pad))
    fig.paste(new_page, (panel_w + pad * 2, label_h + pad))
    d = ImageDraw.Draw(fig)
    try:
        f = ImageFont.truetype("arialbd.ttf", 17)
    except OSError:
        f = ImageFont.load_default()
    d.text((pad + 4, 10),
           f"before  add_school_seal()   ink colours={m_old['distinct_ink_colours']}",
           font=f, fill=(90, 20, 20))
    d.text((panel_w + pad * 2 + 4, 10),
           f"after   utils/seal.py        ink colours={m_new['distinct_ink_colours']}",
           font=f, fill=(20, 70, 30))
    fig.save(out / "seal_before_after.png")

    print(f"{'metric':32} {'before':>12} {'after':>12}")
    print("-" * 58)
    for k in ("unique_grey_levels_in_ink", "distinct_ink_colours",
              "ink_coverage_pct", "flat_8x8_block_ratio", "highpass_sigma",
              "pure_black_pixels"):
        print(f"{k:32} {str(m_old.get(k)):>12} {str(m_new.get(k)):>12}")
    print(f"\nwrote {out / 'seal_before_after.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
