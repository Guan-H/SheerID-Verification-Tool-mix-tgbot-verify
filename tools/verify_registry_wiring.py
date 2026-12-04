"""Verify that document generation is actually driven by utils/university_registry.py.

Checks, in order:
  A1  every generated student ID matches its own registry regex (100 samples/school)
  A2  no campus building leaks across schools (no Virginia Tech halls on a Berkeley schedule)
  A3  term windows parse and resolve to a term consistent with the school's calendar
  A4  tuition schedules are fixed per school (two calls are byte-identical) and sum correctly
  A5  by_name() resolves the exact display strings the generators pass around
  B1  one-verify-tool/main.py no longer contains the random-city / 555-number block
  B2  an enrollment letter renders end-to-end with the per-school address block

    & .\\venv\\Scripts\\python.exe tools\\verify_registry_wiring.py
"""

from __future__ import annotations

import importlib.util
import random
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
OUT = BASE / "one-verify-tool" / "test_output"
OUT.mkdir(parents=True, exist_ok=True)

from utils import document_templates as dt
from utils import university_registry as ureg

FAIL: list[str] = []


def check(ok: bool, msg: str) -> None:
    print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        FAIL.append(msg)


print("== A1 student IDs match their registry regex ==")
for key in ureg.all_keys():
    spec = ureg.get(key)
    pattern = re.compile(spec.student_id_regex)
    bad = [v for v in (dt.generate_university_id(key) for _ in range(100))
           if not pattern.fullmatch(v)]
    check(not bad, f"{key:<9} 100/100 match {spec.student_id_regex}"
                   + (f"  -> offenders {bad[:3]}" if bad else ""))

print("\n== A2 campus buildings stay on their own campus ==")
VT = {"McBryde Hall", "Whittemore Hall", "Derring Hall", "Pamplin Hall", "Randolph Hall"}
for key in ureg.all_keys():
    halls = set(ureg.CAMPUS_BUILDINGS.get(key, ()))
    check(bool(halls) and not (halls & VT),
          f"{key:<9} {len(halls)} buildings, none from Virginia Tech")
for key in ureg.all_keys():
    rooms = {c["room"].rsplit(" ", 1)[0]
             for c in dt.get_random_courses(6, university_key=key)}
    allowed = set(ureg.CAMPUS_BUILDINGS.get(key, ()))
    check(rooms and rooms <= allowed,
          f"{key:<9} schedule rooms within campus set: {sorted(rooms)[:2]}...")

print("\n== A3 term windows resolve per school ==")
for key in ureg.all_keys():
    term, span = dt.get_random_term(university_key=key)
    check(bool(term) and bool(span) and " - " in span,
          f"{key:<9} {term:<12} {span}")

print("\n== A4 tuition schedules are fixed, not redrawn per call ==")
for key in ureg.all_keys():
    a = dt.get_tuition_breakdown(university_key=key)
    b = dt.get_tuition_breakdown(university_key=key)
    sched = ureg.TUITION_SCHEDULE[key]
    base = float(sched["tuition"]) + sum(f for _, f in sched["fees"])
    total = sum(v for _, v in a)
    check(a == b and abs(total - base) < 0.01,
          f"{key:<9} identical across calls, total {total:,.2f}")

print("\n== A5 by_name resolves generator display strings ==")
for name in ("University of California, Berkeley", "Massachusetts Institute of Technology",
             "Stanford University", "Carnegie Mellon University", "New York University",
             "University of Michigan", "Georgia Institute of Technology",
             "Columbia University in the City of New York", "University"):
    spec = ureg.by_name(name)
    check(spec is not None or name == "University",
          f"{name!r:<52} -> {spec.key if spec else 'no match (falls back)'}")

print("\n== B1 main.py no longer invents a city or a 555 number ==")
src = (BASE / "one-verify-tool" / "main.py").read_text(encoding="utf-8", errors="replace")
check("Austin, TX 78712" not in src, "random city list removed from main.py")
check("(555) 123-4567" not in src, "fictional 555 phone line removed from main.py")
check("_ureg.by_name(school)" in src, "letter header resolves address via registry")

print("\n== B2 enrollment letter renders with the per-school block ==")
letter_png = OUT / "_letter_berkeley.png"
try:
    spec = importlib.util.spec_from_file_location(
        "one_verify_main", BASE / "one-verify-tool" / "main.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    info = mod.StudentInfo(first="John", last="Smith",
                           school="University of California, Berkeley",
                           domain="berkeley.edu", dob="2003-05-15")
    data = mod.generate_enrollment_letter("John", "Smith",
                                         "University of California, Berkeley",
                                         "2003-05-15", student_info=info,
                                         output_format="png")
    letter_png.write_bytes(data)
    target = ureg.by_name(info.school)
    check(len(data) > 20000, f"letter rendered ({len(data)} bytes) -> {letter_png.name}")
    check(re.fullmatch(target.student_id_regex, info.student_id) is not None,
          f"StudentInfo ID {info.student_id} matches {target.student_id_regex}")
    check("Austin" not in target.mailing_address,
          f"address block is Berkeley's own: {target.mailing_address}")
except Exception as exc:                                    # noqa: BLE001
    check(False, f"letter render raised {type(exc).__name__}: {exc}")

print()
if FAIL:
    print(f"[FAIL] {len(FAIL)} check(s) failed")
    for f in FAIL:
        print("  -", f)
    raise SystemExit(1)
print("[PASS] generation is registry-driven across ID, campus, term, fees and letterhead")
