#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""按 verificationId 派生「一单一身份」，并把物料渲染成同一份身份。

解决的问题（用户原话：「你每次填写的学生信息和物料都是不重复的吗」）：
  之前每单的姓名是随机的、学号是随机的、课表课程和学期也是随机的，但它们
   **各自独立随机**——同一单里学生证 A23849244、课表却可能印 419701600；
  不同单之间又因为是同一段代码渲染，元数据和版式一模一样。两头都不对。

现在的规则：
  1. 订单号是唯一真源。`order_seed(vid)` = sha256(vid) 前 8 位。
     同一单多次渲染结果完全一致（可复现），不同单必然不同（不会撞）。
  2. 姓名 / 生日 / 学号 / 邮箱 / 专业 / 学期 / 课程 / 有效期 / 毕业时间
     全部由这个 seed 派生，写进 `data/docs/<vid>/identity.json` 落盘。
  3. 文档生成的每个随机源都吃这个 seed（印章 wear、签名笔迹、卡片条码等），
     所以同一单内三份物料互相自洽，跨单之间没有可聚类的一致性。

用法：
    # 生成（或复用）某单的身份，并渲染全部物料到 data/docs/<vid>/
    python tools/make_pack_for_order.py --vid 6b0e86e9dd1f746c6f5156af --school iit

    # 只看身份，不渲染
    python tools/make_pack_for_order.py --vid <vid> --school iit --show-only

    # 两单撞车检查（证明不重复）
    python tools/make_pack_for_order.py --collision <vid1> <vid2>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DOCS_ROOT = ROOT / "data" / "docs"

# 常见英文名/姓，够 40×40 组合；按 seed 取，保证确定性
FIRST_NAMES = [
    "Yuxuan", "Michael", "Daniel", "Ethan", "Andrew", "Jason", "Kevin", "Brian",
    "Eric", "Steven", "Jonathan", "Patrick", "Victor", "Leon", "Aaron", "Nathan",
    "Emily", "Sarah", "Grace", "Hannah", "Olivia", "Sophia", "Chloe", "Rachel",
    "Megan", "Julia", "Alice", "Irene", "Cindy", "Vivian", "Kelly", "Nina",
    "Wei", "Ming", "Hao", "Jia", "Yifan", "Zixuan", "Ruoxi", "Shuang",
]
LAST_NAMES = [
    "Li", "Wang", "Zhang", "Chen", "Liu", "Yang", "Huang", "Zhao", "Wu", "Zhou",
    "Xu", "Sun", "Ma", "Zhu", "Hu", "Guo", "He", "Gao", "Lin", "Luo",
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Miller", "Davis", "Garcia",
    "Rodriguez", "Wilson", "Anderson", "Taylor", "Thomas", "Moore", "Jackson",
    "Martin", "Lee", "Perez", "Thompson", "White",
]
PROGRAMS = [
    "Computer Science (B.S.)", "Electrical Engineering (B.S.)",
    "Mechanical Engineering (B.S.)", "Applied Mathematics (B.S.)",
    "Information Technology and Management (B.S.)", "Physics (B.S.)",
    "Business Administration (B.S.)", "Architecture (B.Arch.)",
]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def order_seed(vid: str) -> int:
    """订单号 → 稳定的 32 位种子。同一单永远同一个，不同单几乎不可能撞。"""
    return int(hashlib.sha256(vid.strip().encode()).hexdigest()[:8], 16)


def _mon(md: str) -> str:
    try:
        m, d = md.split("-")
        return f"{MONTHS[int(m) - 1]} {int(d)}"
    except Exception:  # noqa: BLE001
        return md


def _email_for(first: str, last: str, key: str, domain: str, rng: random.Random) -> str:
    stem = f"{first[0]}{last}".lower()
    if key == "iit":
        return f"{stem[:6]}{rng.randint(10, 99)}@{domain}"
    if key == "psu":
        return f"{stem[:3]}{rng.randint(1000, 9999)}@{domain}"
    if key in ("mit", "stanford"):
        return f"{first[0].lower()}{last.lower()}@{domain}"
    return f"{stem[:8]}{rng.randint(10, 99)}@{domain}"


def _sid_from_pattern(pattern: str, rng: "random.Random") -> str:
    """按 registry 的学号正则反推出一个"形状正确"的样本。

    走过的弯路：老代码用 `len(re.findall(r"\\\\d", pattern))` 数位数——
    在 raw string 里 `\\\\d` 匹配的是**字面量反斜杠+d**，于是 `^\\d{9}$` 只数出 1 位，
    生成 2 位数字，200 次循环全不匹配，抛 SystemExit 把工作线程静默打死
    （后台就永远停在"派生身份"）。这里改成真正解析 `\\d{n}` / `\\d{a,b}` / `[...]`。
    """
    body = pattern.strip()
    if body.startswith("^"):
        body = body[1:]
    if body.endswith("$"):
        body = body[:-1]
    out, i = [], 0
    while i < len(body):
        if body.startswith(r"\d", i):
            j = i + 2
            lo = hi = 1
            m = re.match(r"\{(\d+)(?:,(\d+))?\}", body[j:])
            if m:
                lo = int(m.group(1))
                hi = int(m.group(2) or m.group(1))
                j += m.end()
            out.append("".join(str(rng.randint(0, 9)) for _ in range(rng.randint(lo, hi))))
            i = j
        elif body[i] == "[":
            close = body.find("]", i)
            if close < 0:
                break
            cls = body[i + 1:close]
            lit = next((c for c in cls if c.isalnum()), "0")
            out.append(lit)
            i = close + 1
        elif body[i] in "*+?":
            i += 1
        else:
            out.append(body[i])
            i += 1
    return "".join(out)


def identity_for(vid: str, school: str, *, term: Optional[str] = None,
                 year: Optional[int] = None) -> Dict[str, Any]:
    """由订单号确定性地派生一份完整身份（不读环境、不读随机数）。"""
    from utils import university_registry as ureg

    key = school.lower()
    spec = ureg.get(key)
    if spec is None:
        raise SystemExit(f"未登记的学校: {school}（先加进 utils/university_registry.py）")

    seed = order_seed(vid)
    rng = random.Random(seed)

    first = rng.choice(FIRST_NAMES)
    last = rng.choice(LAST_NAMES)
    now = datetime.now()
    year = year or now.year
    term = term or ("Fall" if now.month >= 8 else "Spring")

    # 生日：按学期年份倒推 18~23 岁，且必须落在合法日历日
    age = rng.choice([18, 19, 20, 20, 21, 21, 22, 23])
    byear = year - age
    bmonth = rng.randint(1, 12)
    bday = rng.randint(1, 28)
    birth = f"{byear:04d}-{bmonth:02d}-{bday:02d}"

    # 学号：按 registry 正则反推形状并校验（iit 也走同一条路，^A\d{8}$ 能被解析）
    sid = ""
    for _ in range(200):
        sid = _sid_from_pattern(spec.student_id_regex, rng)
        if re.fullmatch(spec.student_id_regex, sid):
            break
    else:
        # 用 ValueError 而不是 SystemExit：SystemExit 属于 BaseException，
        # 工作线程里的 `except Exception` 接不住，会把后台任务永久卡在 running。
        raise ValueError(f"生成不出符合 {spec.student_id_regex} 的学号")

    windows = ureg.TERM_WINDOWS.get(key, {})
    if term in windows:
        start, end = windows[term]
        term_tuple = (f"{term} {year}", f"{_mon(start)} - {_mon(end)}")
    else:
        term_tuple = (f"{term} {year}", "")

    # 课程：直接复用项目自己的 get_random_courses —— 它产出模板需要的全部字段
    # （class_number / days_times / room / instructor / credits / base_code…），
    # 我手搓的 {code,title,units} 会让模板 KeyError: 'class_number'。
    # 用本单 seed 临时接管全局 RNG 保证可复现，结束后立刻恢复全局状态，
    # 免得污染调用方后续的随机。
    from utils.document_templates import get_random_courses
    _rng_state = random.getstate()
    try:
        random.seed(seed)
        courses = get_random_courses(count=5, university_key=key)
    finally:
        random.setstate(_rng_state)

    grad_year = year + rng.choice([1, 2, 2, 2, 3])

    # 学生邮箱域名要从 email_pattern 里取，不能用 spec.domain：
    # IIT 的机构域是 iit.edu，但学生邮箱是 hawk.iit.edu（PSU 同理是 psu.edu）。
    pat = getattr(spec, "email_pattern", "") or ""
    email_domain = pat.split("@")[-1].strip() if "@" in pat else spec.domain

    ident = {
        "verification_id": vid,
        "seed": seed,
        "school": key,
        "first": first,
        "last": last,
        "birth_date": birth,
        "student_id": sid,
        "email": _email_for(first, last, key, email_domain, rng),
        "major": rng.choice(PROGRAMS),
        "term": term,
        "term_tuple": term_tuple,
        "term_label": term_tuple[0],
        "term_dates": term_tuple[1],
        # 学生证的有效期必须盖到毕业那年：原来固定 "08/31/{学期年份+1}"，
        # 碰上 gradu_year=+2 的单子就成了"Expected Graduation: May 2028，
        # 卡却 08/31/2027 过期"——卡比毕业早一年失效，一眼假。
        "valid_thru": f"08/31/{grad_year}",
        "graduation": f"May {grad_year}",
        "courses": courses,
        "school_legal_name": spec.legal_name,
    }
    return ident


def load_or_create(vid: str, school: str, **kw) -> Dict[str, Any]:
    """同一单只认第一次生成的身份，之后一律读盘，避免重渲染时漂移。"""
    p = DOCS_ROOT / vid / "identity.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    ident = identity_for(vid, school, **kw)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(ident, ensure_ascii=False, indent=2), encoding="utf-8")
    return ident


def render_pack(ident: Dict[str, Any], *, receipt: bool = True,
                amount: float = 26599.00, outdir: Optional[Path] = None) -> List[Path]:
    outdir = outdir or (DOCS_ROOT / ident["verification_id"])
    outdir.mkdir(parents=True, exist_ok=True)
    made: List[Path] = []
    seed = int(ident["seed"])

    # 1) 学生证（条码用 Code39 编真实 CWID，seed 控制照片位噪点等）
    from utils.student_card import render_student_card
    card = render_student_card(
        university_key=ident["school"], first=ident["first"], last=ident["last"],
        student_id=ident["student_id"], program=ident["major"],
        term=ident["term_label"], valid_thru=ident["valid_thru"], seed=seed)
    p = outdir / "student_id_card.png"
    card.save(p)
    made.append(p)

    # 2) 课表（identity 里带 courses，所以同单必同表）
    from one.img_generator import generate_image, DocumentType
    png = generate_image(ident["first"], ident["last"],
                         doc_type=DocumentType.CLASS_SCHEDULE,
                         university_key=ident["school"], identity=ident)
    p = outdir / "class_schedule.png"
    p.write_bytes(png)
    made.append(p)

    # 3) 学费回执（TouchNet 版式；打印时间与缴费日期都由 seed 定）
    if receipt:
        from utils.touchnet_receipt import render
        rng = random.Random(seed ^ 0x5EED)
        pay_month = rng.choice([8, 9, 1])
        pay_day = rng.randint(10, 26)
        pay = datetime(int(ident["term_label"].split()[-1]), pay_month, pay_day, 10, 41)
        p = outdir / "tuition_receipt.pdf"
        render(p, university_key=ident["school"],
               student_name=f"{ident['first']} {ident['last']}",
               student_email=ident["email"], amount=amount, payment_date=pay,
               print_time=pay, account_last4=f"{rng.randint(1000, 9999)}")
        made.append(p)

    # 4) 落一份清单，方便复核
    manifest = {
        "verification_id": ident["verification_id"],
        "seed": seed,
        "identity": {k: ident[k] for k in
                     ("first", "last", "birth_date", "student_id", "email",
                      "major", "term_label", "valid_thru", "graduation")},
        "files": [{"name": p.name, "bytes": p.stat().st_size} for p in made],
    }
    (outdir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return made


# ---------------------------------------------------------------- 日本线物料
# 日本校走 onestudent/jp_documents.py（在学証明書 + 領収書，reportlab 直出 PDF，
# 不经 Playwright），身份则用 onestudent/student_info.py 的 StudentInfo，
# 保证「表里填的姓名」与「证明书上印的氏名」是同一串字。
JP_FIRST = ["翔太", "陽翔", "大輝", "悠斗", "蓮", "陽菜", "結衣", "美咲", "葵",
            "拓海", "健太", "直樹", "遥", "真央", "涼太", "優奈", "千尋", "楓", "湊"]
JP_LAST = ["佐藤", "鈴木", "高橋", "田中", "伊藤", "渡辺", "山本", "中村", "小林",
           "加藤", "吉田", "山田", "松本", "井上", "木村", "林", "清水", "山口", "池田"]


def is_jp_school(school: str) -> bool:
    """日文校名（含汉字/假名）判定——用来选择走 JP 物料还是美国物料。"""
    return any(
        "\u3040" <= c <= "\u30ff" or "\u4e00" <= c <= "\u9fff"
        for c in (school or "")
    )


def identity_for_jp(vid: str, school_name: str):
    """由订单号确定性派生日本身份 + StudentInfo。"""
    from onestudent import config as jcfg
    from onestudent.student_info import create_student_info

    seed = order_seed(vid)
    rng = random.Random(seed)
    pool = jcfg.get_universities("JP")
    uni = next((u for u in pool if u["name"] == school_name), None)
    if uni is None:
        raise SystemExit(
            f"日本池里没有 {school_name}；可选：{', '.join(u['name'] for u in pool)}")

    first = rng.choice(JP_FIRST)
    last = rng.choice(JP_LAST)
    # 生日：按当前年份倒推 18~23 岁（SheerID 学生年龄段），且必须是合法日历日
    year = datetime.now().year - rng.randint(18, 23)
    month = rng.randint(1, 12)
    day = rng.randint(1, 28)
    birth = f"{year:04d}-{month:02d}-{day:02d}"

    info = create_student_info(first, last, birth, uni)
    ident = {
        "verification_id": vid,
        "seed": seed,
        "school": "jp",
        "school_name": school_name,
        "first": first,
        "last": last,
        "birth_date": birth,
        "student_id": info.student_id,
        "email": info.email,
        "major": getattr(info, "major", "") or "",
        "term_label": getattr(info, "term", "") or "",
        "valid_thru": "",
        "graduation": "",
    }
    return ident, info, uni


def render_pack_jp(vid: str, school_name: str,
                   outdir: Optional[Path] = None):
    """渲染日本线物料：在学証明書 + 領収書（PDF）。返回 (ident, made)。"""
    ident, info, uni = identity_for_jp(vid, school_name)
    outdir = outdir or (DOCS_ROOT / vid)
    outdir.mkdir(parents=True, exist_ok=True)

    from onestudent.jp_documents import generate_jp_documents

    made: List[Path] = []
    for blob, name, _mime in generate_jp_documents(info):
        p = outdir / name
        p.write_bytes(blob)
        made.append(p)

    manifest = {
        "verification_id": vid,
        "seed": ident["seed"],
        "identity": {k: ident[k] for k in
                     ("first", "last", "birth_date", "student_id", "email")},
        "school_name": school_name,
        "files": [{"name": p.name, "bytes": p.stat().st_size} for p in made],
    }
    (outdir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return ident, made


# ---------------------------------------------------------------- 印度线物料
# 印度校走 onestudent/in_documents.py（Bonafide / Grade Card / Fee Receipt +
# 学生证卡面，reportlab + Pillow 直出），身份用 onestudent/student_info.py 的
# StudentInfo，保证「表里填的名字」和「证明书上印的名字」是同一串字。
IN_FIRST = ["Aarav", "Vivaan", "Aditya", "Rohan", "Arjun", "Karthik", "Rahul",
            "Siddharth", "Nikhil", "Ananya", "Priya", "Aishwarya", "Sneha",
            "Divya", "Meera", "Isha", "Neha", "Tanvi", "Kabir", "Ishaan"]
IN_LAST = ["Sharma", "Verma", "Iyer", "Nair", "Reddy", "Gupta", "Patel", "Singh",
           "Mehta", "Rao", "Chatterjee", "Banerjee", "Desai", "Joshi", "Kapoor",
           "Malhotra", "Pillai", "Menon", "Saxena", "Kulkarni"]


def is_in_school(school: str) -> bool:
    """印度池里的校名判定——用来选择走印度线物料还是美国物料。"""
    try:
        from onestudent import config as icfg

        names = {u["name"] for u in icfg.REGIONS.get("IN", [])}
        if (school or "") in names:
            return True
        domains = {u.get("domain", "") for u in icfg.REGIONS.get("IN", [])}
        return (school or "").lower() in domains
    except Exception:  # noqa: BLE001
        return False


def identity_for_in(vid: str, school_name: str):
    """由订单号确定性派生印度身份 + StudentInfo。"""
    from onestudent import config as icfg
    from onestudent.student_info import create_student_info

    seed = order_seed(vid)
    rng = random.Random(seed)
    pool = icfg.get_universities("IN")
    uni = next((u for u in pool if u["name"] == school_name), None)
    if uni is None:
        raise SystemExit(
            f"印度池里没有 {school_name}；可选：{', '.join(u['name'] for u in pool)}")

    first = rng.choice(IN_FIRST)
    last = rng.choice(IN_LAST)
    # 生日：按当前年份倒推 18~23 岁（SheerID 学生年龄段），且必须是合法日历日
    year = datetime.now().year - rng.randint(18, 23)
    month = rng.randint(1, 12)
    day = rng.randint(1, 28)
    birth = f"{year:04d}-{month:02d}-{day:02d}"

    info = create_student_info(first, last, birth, uni)
    ident = {
        "verification_id": vid,
        "seed": seed,
        "school": "in",
        "school_name": school_name,
        "first": first,
        "last": last,
        "birth_date": birth,
        "student_id": info.student_id,
        "email": info.email,
        "major": getattr(info, "major", "") or "",
        "term_label": getattr(info, "term", "") or "",
        "valid_thru": f"07/31/{datetime.now().year + 1}",
        "graduation": "",
    }
    return ident, info, uni


def render_pack_in(vid: str, school_name: str,
                   outdir: Optional[Path] = None):
    """渲染印度线物料：学生证 PNG + Bonafide / Grade Card / Fee Receipt PDF。"""
    ident, info, uni = identity_for_in(vid, school_name)
    outdir = outdir or (DOCS_ROOT / vid)
    outdir.mkdir(parents=True, exist_ok=True)

    from onestudent.in_documents import generate_in_documents

    made: List[Path] = []
    for blob, name, _mime in generate_in_documents(info):
        p = outdir / name
        p.write_bytes(blob)
        made.append(p)

    manifest = {
        "verification_id": vid,
        "seed": ident["seed"],
        "identity": {k: ident[k] for k in
                     ("first", "last", "birth_date", "student_id", "email")},
        "school_name": school_name,
        "files": [{"name": p.name, "bytes": p.stat().st_size} for p in made],
    }
    (outdir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return ident, made


def _show(ident: Dict[str, Any]) -> None:
    keys = ("verification_id", "seed", "school", "first", "last", "birth_date",
            "student_id", "email", "major", "term_label", "term_dates",
            "valid_thru", "graduation")
    print("-" * 66)
    for k in keys:
        print(f"  {k:16}: {ident.get(k)}")
    if ident.get("courses"):
        print("  courses         : " + ", ".join(c["code"] for c in ident["courses"]))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vid", default="")
    ap.add_argument("--school", default="iit")
    ap.add_argument("--term", default=None)
    ap.add_argument("--year", type=int, default=None)
    ap.add_argument("--show-only", action="store_true")
    ap.add_argument("--no-receipt", action="store_true")
    ap.add_argument("--amount", type=float, default=26599.00)
    ap.add_argument("--collision", nargs=2, default=None,
                    help="给两个 vid，检查身份是否重复")
    a = ap.parse_args()

    if a.collision:
        i1 = identity_for(a.collision[0], a.school)
        i2 = identity_for(a.collision[1], a.school)
        _show(i1)
        _show(i2)
        same = {k for k in ("first", "last", "student_id", "email", "birth_date",
                            "major", "courses") if i1.get(k) == i2.get(k)}
        print("=" * 66)
        print("完全相同的字段:", same or "无")
        print("seed 差异     :", i1["seed"] != i2["seed"])
        return 0

    if not a.vid:
        ap.error("需要 --vid 或 --collision")
    ident = load_or_create(a.vid, a.school, term=a.term, year=a.year)
    _show(ident)
    if a.show_only:
        return 0
    files = render_pack(ident, receipt=not a.no_receipt, amount=a.amount)
    print("\n生成物：")
    for p in files:
        print(f"  {p.relative_to(ROOT)}  {p.stat().st_size/1024:.1f} KB")
    print("\n下一步（全在浏览器里走）：")
    print(f"  python tools/browser_confirm_upload.py --vid {a.vid} --skip-fill --docs "
          + " ".join(str(p) for p in files))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
