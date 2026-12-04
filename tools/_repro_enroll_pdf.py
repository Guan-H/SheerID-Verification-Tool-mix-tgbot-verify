"""复现 / 校验：enrollment_verification.pdf 分页与印章被切断问题。

用法：
    python tools/_repro_enroll_pdf.py            # 生成当前代码的 PDF + 页面截图
    python tools/_repro_enroll_pdf.py --tag after

输出到 admin_web/static/generated/_repro/：
    <tag>.pdf            真实 PDF
    <tag>_p1.png ...     每页 90dpi 光栅图（肉眼确认印章/照片）
    <tag>_metrics.json   浏览器里量到的版面尺寸与分页诊断
"""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from one.img_generator import (  # noqa: E402
    DocumentType, generate_html, generate_pdf,
)

OUT = ROOT / "admin_web" / "static" / "generated" / "_repro"
OUT.mkdir(parents=True, exist_ok=True)


def measure(html: str, label: str) -> dict:
    """在 Chromium 打印媒体下量版面：容器高度、是否溢出 Letter 可打印区。"""
    from playwright.sync_api import sync_playwright

    m: dict = {}
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        page = b.new_page()
        page.set_content(html, wait_until="load")
        page.emulate_media(media="print")          # 和 page.pdf() 一致的媒体查询
        page.wait_for_timeout(300)
        m = page.evaluate(
            """() => {
                const c = document.querySelector('.letter-container');
                const r = c.getBoundingClientRect();
                const s = document.querySelector('.seal');
                const sr = s ? s.getBoundingClientRect() : null;
                return {
                    bodyScrollH: document.body.scrollHeight,
                    bodyScrollW: document.body.scrollWidth,
                    container: {w: r.width, h: r.height, top: r.top, left: r.left},
                    seal: sr ? {top: sr.top, left: sr.left, w: sr.width, h: sr.height} : null,
                    viewport: {w: window.innerWidth, h: window.innerHeight},
                };
            }"""
        )
        # Letter 0.4in 边距下的可打印区（CSS px @96dpi）
        m["printable_px"] = {"w": (8.5 - 0.8) * 96, "h": (11 - 0.8) * 96}
        m["overflow_x_px"] = round(m["container"]["w"] + m["container"]["left"]
                                   - m["printable_px"]["w"], 1)
        m["overflow_y_px"] = round(m["container"]["h"] + m["container"]["top"]
                                   - m["printable_px"]["h"], 1)
        m["label"] = label
        b.close()
    return m


def main() -> int:
    tag = "before"
    if "--tag" in sys.argv:
        tag = sys.argv[sys.argv.index("--tag") + 1]

    html = generate_html("Yuxuan", "Li",
                         doc_type=DocumentType.ENROLLMENT_VERIFICATION,
                         university_key="iit")
    try:
        m = measure(html, tag)
    except Exception as exc:                                   # noqa: BLE001
        m = {"measure_error": f"{type(exc).__name__}: {exc}"}

    blob = generate_pdf("Yuxuan", "Li",
                        doc_type=DocumentType.ENROLLMENT_VERIFICATION,
                        university_key="iit")
    pdf = OUT / f"{tag}.pdf"
    pdf.write_bytes(blob)

    import pymupdf
    doc = pymupdf.open(pdf)
    m["pages"] = doc.page_count
    m["page0_pts"] = [round(doc[0].rect.width, 1), round(doc[0].rect.height, 1)]
    for i, pg in enumerate(doc):
        pg.get_pixmap(dpi=90).save(str(OUT / f"{tag}_p{i + 1}.png"))
    # 每页上的图片对象数量（印章 = 1 个 XObject），用于判断印章是否被切到两页
    m["images_per_page"] = [len(pg.get_images(full=True)) for pg in doc]
    doc.close()

    (OUT / f"{tag}_metrics.json").write_text(
        json.dumps(m, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(m, indent=2, ensure_ascii=False))
    print(f"\nPDF -> {pdf}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
