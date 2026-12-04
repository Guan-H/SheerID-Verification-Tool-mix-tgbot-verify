"""生成一套**自洽**的 IIT 学生身份物料：学生证 + 课表（+ 可选学费回执）。

为什么要统一 identity：之前课表和卡片各生成各的学号/学期，同一个人在不同文件里
对不上号——这是审核最容易抓的矛盾。这里一次定下 name / CWID / email / 专业 /
学期，然后所有文档都用这一份。

用法：
    python tools/make_iit_pack.py --first Yuxuan --last Li
    python tools/make_iit_pack.py --first Yuxuan --last Li --photo data/photos/x.jpg
    python tools/make_iit_pack.py --school iit --first ... --term Spring
"""
from __future__ import annotations

import argparse
import random
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

OUT_DEFAULT = ROOT / "one-verify-tool" / "test_output" / "sheerid"

PROGRAMS = [
    "Computer Science (B.S.)",
    "Electrical Engineering (B.S.)",
    "Mechanical Engineering (B.S.)",
    "Information Technology and Management (B.S.)",
    "Applied Mathematics (B.S.)",
]


def build_identity(*, school: str, first: str, last: str, term_name: str,
                   seed: int | None) -> dict:
    """把一份身份的全部派生字段算出来（学号/邮箱/学期区间/毕业时间）。"""
    from utils import university_registry as ureg

    key = school.lower()
    spec = ureg.get(key)
    if spec is None:
        raise SystemExit(f"未登记的学校: {school}（先去 utils/university_registry.py 加）")

    rng = random.Random(seed if seed is not None else f"{first}|{last}|{key}")

    # 学号：按 registry 的正则生成，保证格式与真实规则一致
    import re
    sid = ""
    for _ in range(50):
        if key == "iit":
            sid = f"A{rng.randint(0, 9)}{rng.randint(0, 9999999):07d}"
        else:
            digits = spec.student_id_regex.count("\\d")
            sid = str(rng.randint(1, 9)) + "".join(str(rng.randint(0, 9)) for _ in range(max(digits - 1, 1)))
        if re.fullmatch(spec.student_id_regex, sid):
            break
    else:
        raise SystemExit(f"生成不出符合 {spec.student_id_regex} 的学号")

    # 邮箱：按学校规则（IIT = 首字母+姓 截断 + 2 位数字 @hawk.iit.edu）
    from utils.document_templates import generate_university_email
    email = generate_university_email(first, last, key)

    # 学期：优先用 registry 的 TERM_WINDOWS，未登记就退回「当前学年 Fall」
    term_label, term_dates = (term_name, "")
    windows = ureg.TERM_WINDOWS.get(key, {})
    if term_name in windows:
        start, end = windows[term_name]
        year = datetime.now().year
        term_dates = f"{_mon(start)} - {_mon(end)}"
        term_tuple = (f"{term_name} {year}", term_dates)
    else:
        term_tuple = (f"{term_name} {datetime.now().year}", "")

    program = rng.choice(PROGRAMS)
    grad_year = datetime.now().year + rng.choice([1, 2, 2, 2, 3])
    valid_thru = f"08/31/{datetime.now().year + 1}"

    return {
        "school": key,
        "first": first,
        "last": last,
        "student_id": sid,
        "email": email,
        "major": program,
        "term_tuple": term_tuple,
        "term_label": term_tuple[0],
        "valid_thru": valid_thru,
        "graduation": f"May {grad_year}",
    }


def _mon(md: str) -> str:
    """'08-17' -> 'Aug 17'"""
    names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
             "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    try:
        m, d = md.split("-")
        return f"{names[int(m) - 1]} {int(d)}"
    except Exception:
        return md


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--school", default="iit")
    ap.add_argument("--first", required=True)
    ap.add_argument("--last", required=True)
    ap.add_argument("--term", default="Fall")
    ap.add_argument("--photo", default=None)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--outdir", default=str(OUT_DEFAULT))
    ap.add_argument("--receipt", action="store_true", help="同时生成学费回执 PDF")
    ap.add_argument("--amount", type=float, default=26599.00)
    a = ap.parse_args()

    ident = build_identity(school=a.school, first=a.first, last=a.last,
                           term_name=a.term, seed=a.seed)
    outdir = Path(a.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    print("=" * 68)
    for k in ("school", "first", "last", "student_id", "email", "major",
              "term_label", "valid_thru", "graduation"):
        print(f"  {k:12} : {ident[k]}")
    print("=" * 68)

    # 1) 学生证
    from utils.student_card import render_student_card
    card = render_student_card(
        university_key=ident["school"], first=ident["first"], last=ident["last"],
        student_id=ident["student_id"], program=ident["major"],
        term=ident["term_label"], valid_thru=ident["valid_thru"], photo=a.photo)
    card_path = outdir / f"{ident['school']}_student_id.png"
    card.save(card_path)
    print("card      :", card_path, card.size)

    # 2) 课表（同一份 identity）
    from one.img_generator import generate_image, DocumentType
    png = generate_image(ident["first"], ident["last"], doc_type=DocumentType.CLASS_SCHEDULE,
                         university_key=ident["school"], identity=ident)
    sched_path = outdir / f"{ident['school']}_class_schedule.png"
    sched_path.write_bytes(png)
    print("schedule  :", sched_path, f"{len(png)/1024:.1f} KB")

    # 3) 学费回执（可选，走 TouchNet 模板）
    if a.receipt:
        from utils.touchnet_receipt import render
        rc_path = outdir / f"{ident['school']}_tuition_receipt.pdf"
        render(rc_path, university_key=ident["school"],
               student_name=f"{ident['first']} {ident['last']}",
               student_email=ident["email"], amount=a.amount)
        print("receipt   :", rc_path)

    print("\n下一步：两张 PNG 就是可直接上传的物料（学生证 + 课表），")
    print("        机构必须与 SheerID 表单里填的 organization 一致。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
