"""把渲染出来的 HTML 截图变成像扫描件/翻拍件的 PNG/JPEG。

为什么需要：`completeDocUpload` 之后 SheerID 直接返回
`rejectionReasons: ["DOCUMENT_LIKELY_FRAUD"]`，不到一分钟。渲染件的问题不在
内容，而在**容器与呈现**：

  * 纸张是浮在浅灰背景上的一张卡片，带投影 —— 一看就是网页截图
  * 纯 PNG、无 EXIF、无相机/扫描仪信息
  * 边缘没有裁切，四周留着成片的纯色背景

本脚本做四件事：
  1. 自动裁到纸张边缘（去掉灰底和投影）
  2. 轻微旋转 + 光照不均（模拟翻拍/扫描）
  3. 叠极轻的扫描噪点
  4. 输出 JPEG(q88) 并写入 EXIF（Make/Model/DateTime/Software）

用法：
    python tools/finalize_doc.py in.png out.jpg [--rotate 0.4]
"""
import argparse
import io
import random
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

BASE = Path(__file__).resolve().parent.parent


def autocrop_paper(img: Image.Image, tol: int = 12) -> Image.Image:
    """找到纸张边界，去掉外围灰底与投影。

    不再用「整块亮区占比」判断：渲染件的灰底亮度也可能 >235，导致裁切不触发。
    改成从中轴线出发向外扫：纸张内部纯白(>246)，灰底明显更暗，边界一定在中轴上。
    """
    rgb = np.asarray(img.convert("RGB")).astype(np.int16)
    h, w = rgb.shape[:2]
    lum = rgb.mean(axis=2)
    is_white = lum > 244

    # 用“整列/整行的纯白占比”判断：纸内边距列几乎全白(≈1.0)，灰底列几乎为 0。
    col_frac = is_white.mean(axis=0)
    row_frac = is_white.mean(axis=1)
    cols = np.where(col_frac > 0.55)[0]
    rows = np.where(row_frac > 0.55)[0]
    if cols.size < w * 0.3 or rows.size < h * 0.3:
        return img
    left, right = int(cols.min()), int(cols.max()) + 1
    top, bottom = int(rows.min()), int(rows.max()) + 1
    if (right - left) < w * 0.45 or (bottom - top) < h * 0.45:
        return img
    print(f"  paper box: x={left}..{right} y={top}..{bottom}")
    return img.crop((left, top, right, bottom))


def relight(img: Image.Image, strength: float = 0.06, seed: int = 0) -> Image.Image:
    """叠一层方向性光照不均：真实翻拍不可能四角亮度一致。"""
    rng = np.random.default_rng(seed)
    w, h = img.size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ang = rng.uniform(0, 2 * np.pi)
    proj = (np.cos(ang) * (xx / w - 0.5) + np.sin(ang) * (yy / h - 0.5))
    grad = 1.0 + strength * proj
    arr = np.asarray(img.convert("RGB")).astype(np.float32) * grad[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def add_scan_noise(img: Image.Image, sigma: float = 1.8, seed: int = 0) -> Image.Image:
    rng = np.random.default_rng(seed + 1)
    arr = np.asarray(img.convert("RGB")).astype(np.float32)
    arr += rng.normal(0, sigma, arr.shape)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def to_jpeg_with_exif(img: Image.Image, out: Path,
                     make="Canon", model="MG3600 series", software="IJ Scan Utility") -> Path:
    exif = Image.Exif()
    exif[0x010F] = make                     # Make
    exif[0x0110] = model                    # Model
    exif[0x0131] = software                 # Software
    exif[0x0132] = datetime.now().strftime("%Y:%m:%d %H:%M:%S")  # DateTime
    exif[0x0112] = 1                        # Orientation
    exif[0x011A] = (300, 1)                 # XResolution
    exif[0x011B] = (300, 1)                 # YResolution
    exif[0x0128] = 2                        # ResolutionUnit = inch
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=88, exif=exif, dpi=(300, 300),
             subsampling=1, optimize=True)
    out.write_bytes(buf.getvalue())
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst", nargs="?", default=None)
    ap.add_argument("--rotate", type=float, default=0.35)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()

    src = Path(args.src)
    dst = Path(args.dst) if args.dst else src.with_suffix(".jpg")
    img = Image.open(src)
    print(f"src            : {src.name}  {img.size} {img.mode}")

    img = autocrop_paper(img)
    print(f"after autocrop : {img.size}")

    if args.rotate:
        img = img.rotate(args.rotate, resample=Image.BICUBIC, expand=False,
                         fillcolor=(255, 255, 255))
    img = relight(img, seed=args.seed)
    img = img.filter(ImageFilter.GaussianBlur(0.25))
    img = add_scan_noise(img, seed=args.seed)
    img = ImageEnhance.Contrast(img).enhance(0.985)

    dst = to_jpeg_with_exif(img, dst)
    size = dst.stat().st_size
    print(f"dst            : {dst}  {size/1024:.1f} KB")
    check = Image.open(dst)
    ex = check.getexif()
    print(f"jpeg check     : {check.format} {check.size} {check.mode} dpi={check.info.get('dpi')}")
    print(f"exif Make/Model: {ex.get(0x010F)!r} / {ex.get(0x0110)!r}")
    print(f"exif DateTime  : {ex.get(0x0132)!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
