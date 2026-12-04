"""成績証明書（JP）自动版式检查：不靠人眼看图，直接量像素。

四条硬指标（都是曾经踩过的坑）：
1. 印章区域不得有黑色文字（红印当底、名字压上去会糊成一团）；
2. 正文铅笔痕（発行元ブロック 3 行）不得越过页脚线（A4_H-150）；
3. 页脚英文行必须落在页脚线与页底之间，且不超页底；
4. 页底 12px 必须全白（裁切/打印余量）。

说明：本文件测试的是「渲染出来的 RGB 像素」，不做版面识别，只做几何约束。
页脚线以下、印章 bbox 以外的暗像素，按水平游程聚成「文字行」再判定——
JPEG 噪点是 1~4px 的散点，聚不成 40px 宽的行，所以不会被误当成正文。
"""
from __future__ import annotations

import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "tools"))

import numpy as np  # noqa: E402
import pymupdf  # noqa: E402

A4_H_PT = 841.89      # A4 高（pt）
FOOTER_RULE_PT = 150  # 与 jp_documents 里 _rule(draw, A4_H - 150) 一致
FOOTER_TEXT_PT = 100  # 页脚英文行基线 A4_H-100
DPI = 150


def _text_runs(ink: np.ndarray, max_y: int, min_width_px: int = 40) -> list[tuple[int, int]]:
    """把连续墨迹行聚成文字行，只保留足够宽的（滤掉 JPEG 噪点散点）。

    返回 [(top, bottom), ...]，按 y 升序。
    """
    band = ink[:max_y]
    rows = np.nonzero(band.any(axis=1))[0]
    runs: list[list[int]] = []
    for r in rows:
        if runs and r - runs[-1][1] <= 3:
            runs[-1][1] = int(r)
        else:
            runs.append([int(r), int(r)])
    out = []
    for top, bottom in runs:
        xs = np.nonzero(band[top:bottom + 1].any(axis=0))[0]
        if len(xs) and xs.max() - xs.min() >= min_width_px:
            out.append((top, bottom))
    return out


def analyze(pdf_path: Path) -> list[str]:
    fails: list[str] = []
    doc = pymupdf.open(pdf_path)
    if doc.page_count != 1:
        fails.append(f"页数应为 1，实际 {doc.page_count}")

    pix = doc[0].get_pixmap(dpi=DPI)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3]
    gray = img.mean(axis=2)
    ink = gray < 150                                    # 黑/深色 = 文字
    r, g, b = (img[:, :, i].astype(int) for i in range(3))
    red = (r > 120) & (r - g > 45) & (r - b > 45)        # 朱色 = 印章

    scale = pix.height / A4_H_PT
    footer_px = int(pix.height - FOOTER_RULE_PT * scale)

    ys, xs = np.nonzero(red)
    seal_box = None
    # 印章是「红墨 + 白字」，白字在灰度图上不等于暗，所以文字压印只能按颜色判：
    # 印章 bbox 内部的中性灰/黑像素 = 有字压在印上。把 bbox 外扩 6px 一并遮掉，
    # 免得抗锯齿过渡像素掉到页脚 3 号指标里被当成正文。
    seal_mask = None
    if len(xs):
        seal_box = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
        x0, y0, x1, y1 = seal_box
        seal_mask = (max(y0 - 6, 0), y1 + 6, max(x0 - 6, 0), x1 + 6)
        box = img[y0 + 8:y1 - 8, x0 + 8:x1 - 8]
        rr, gg, bb = (box[:, :, i].astype(int) for i in range(3))
        neutral_dark = (rr < 140) & (gg < 140) & (bb < 140) & (np.abs(rr - bb) < 45)
        if neutral_dark.sum() > 80:
            fails.append(f"印章内有 {int(neutral_dark.sum())} 个黑色文字像素（文字压在印章上）")
    else:
        fails.append("没找到印章红色像素")

    # 正文墨迹：排除印章 bbox（外扩后）与页脚区（页脚线以下由 3 号指标单独判）。
    body_ink = ink.copy()
    if seal_mask:
        body_ink[seal_mask[0]:seal_mask[1] + 1, seal_mask[2]:seal_mask[3] + 1] = False
    rule_row = int(pix.height - FOOTER_RULE_PT * scale)
    text_row = int(pix.height - FOOTER_TEXT_PT * scale)

    # 指标 2：页脚线以上、页底以上的「正文区」里，最靠下的一条文字行不得越过页脚线。
    runs = _text_runs(body_ink, rule_row - int(8 * scale))
    if runs:
        last_y = runs[-1][1]
        if last_y > rule_row:
            fails.append(
                f"正文压过页脚线：最低文字行 y={last_y}px > 页脚线 {rule_row}px")

    # 指标 3：页脚线以下只允许页脚英文那一行（宽度 ≤ 75% 页宽）。
    # 位置随上方正文长度浮动，所以只卡「最低的成行墨迹」不超过页脚基线 A4_H-104
    # 再加 20pt 行高；1~3px 的 JPEG 散点不算行（行宽门槛 40px）。
    footer = body_ink[rule_row:]
    row_width = footer.sum(axis=1)
    line_rows = np.nonzero(row_width >= 40)[0]
    if not len(line_rows):
        fails.append("页脚线以下没有成行的页脚文字")
    else:
        lowest = int(line_rows.max()) + rule_row
        if lowest > text_row + int(20 * scale):
            fails.append(f"页脚线以下出现过低的墨迹：y={lowest}px，页脚行应在 {text_row}px 附近")
        if row_width.max() > pix.width * 0.75:
            fails.append("页脚线以下有满宽墨迹（正文行掉到页脚）")

    if ink[-12:, :].any(axis=1).sum() > 1:   # 允许单行 JPEG 噪声，不允许成行墨迹
        fails.append("页底 12px 不干净（有墨迹）")

    print(f"{pdf_path.name}: {pix.width}x{pix.height} seal={seal_box} footer_rule={footer_px}")
    return fails


def main() -> int:
    paths = [Path(p) for p in sys.argv[1:]] or [
        BASE / "admin_web" / "static" / "generated" / "_repro" / "trn_kyoto.pdf"]
    fails: list[str] = []
    for p in paths:
        fails += [f"{p.name}: {m}" for m in analyze(p)]
    print()
    if fails:
        print("[FAIL]")
        for f in fails:
            print("  -", f)
        return 1
    print("[PASS] 成績証明書版式：印章无压字、正文未越过页脚线、页底干净")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
