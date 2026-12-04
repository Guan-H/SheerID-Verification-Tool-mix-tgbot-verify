"""校验：照片池是否真的进了每一份材料（学生证 / 课表 / 在读证明 PDF）。

跑法：python tools/_verify_photo_wiring.py
"""
from __future__ import annotations

import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

OUT = ROOT / "admin_web" / "static" / "generated" / "_repro"
OUT.mkdir(parents=True, exist_ok=True)

from utils.photo_pool import list_photos, pick_photo  # noqa: E402

pool = list_photos()
print(f"照片池: {len(pool)} 张 -> {[p.name for p in pool]}")
print(f"seed='abc' 选中: {pick_photo('abc')}")
print(f"seed 稳定性: {pick_photo('abc') == pick_photo('abc')}")

import make_pack_for_order as mk  # noqa: E402

ident = mk.identity_for("VERIFY-PHOTO-1", "iit")
print(f"身份种子: {ident.get('seed')}  学号: {ident.get('student_id')}")
chosen = pick_photo(str(ident.get("seed") or ""))
print(f"该身份命中照片: {chosen}")

# 1) 学生证 PNG
from utils.student_card import render_student_card  # noqa: E402
card = render_student_card(
    university_key=ident["school"], first=ident["first"], last=ident["last"],
    student_id=ident["student_id"], program=ident["major"],
    term=ident["term_label"], valid_thru=ident["valid_thru"],
    photo=str(chosen) if chosen else None, seed=int(ident["seed"]))
card.save(OUT / "check_student_id_card.png")
print("学生证 ->", OUT / "check_student_id_card.png")

# 2) 课表 PNG
from one.img_generator import DocumentType, generate_image  # noqa: E402
png = generate_image(ident["first"], ident["last"],
                     doc_type=DocumentType.CLASS_SCHEDULE,
                     university_key=ident["school"], identity=ident, photo=chosen)
(OUT / "check_class_schedule.png").write_bytes(png)
print("课表 ->", OUT / "check_class_schedule.png", len(png), "bytes")

# 3) 在读证明 PDF：页数必须是 1
from one.img_generator import generate_pdf  # noqa: E402
pdf = generate_pdf(ident["first"], ident["last"],
                   doc_type=DocumentType.ENROLLMENT_VERIFICATION,
                   university_key=ident["school"], identity=ident, photo=chosen)
(OUT / "check_enrollment.pdf").write_bytes(pdf)
import pymupdf  # noqa: E402
with pymupdf.open(OUT / "check_enrollment.pdf") as doc:
    print("在读证明 PDF 页数:", doc.page_count,
          "图片对象(签名/印章/照片):", len(doc[0].get_images(full=True)))
    doc[0].get_pixmap(dpi=110).save(str(OUT / "check_enrollment_p1.png"))

# 4) 照片池为空时不能崩：临时把池子清空的极端情况用显式空 seed 模拟不了，
#    这里直接验证 photo_data_uri 的兜底路径
from utils.photo_pool import photo_data_uri  # noqa: E402
print("缺省 seed 的照片 URI 长度:", len(photo_data_uri("")))
print("不存在的照片路径 -> 空串:", repr(photo_data_uri("", path=str(OUT / "nope.png"))[:20]))
