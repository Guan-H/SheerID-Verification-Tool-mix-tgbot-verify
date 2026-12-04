"""Render one full document set for a single school so the changes can be eyeballed.

    & .\\venv\\Scripts\\python.exe tools/render_doc_samples.py [school] [outdir]

Defaults to Berkeley, writes PNGs (lossless, so what you see is what the
generator produced before any container-level compression).
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

SCHOOL = sys.argv[1] if len(sys.argv) > 1 else "University of California, Berkeley"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else BASE / "one-verify-tool" / "test_output" / "final"
OUT.mkdir(parents=True, exist_ok=True)

spec = importlib.util.spec_from_file_location(
    "one_verify_main", BASE / "one-verify-tool" / "main.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

from utils import university_registry as ureg

uni = ureg.by_name(SCHOOL)
info = mod.StudentInfo(first="John", last="Smith", school=SCHOOL,
                       domain=(uni.domain if uni else "university.edu"),
                       dob="2003-05-15")

jobs = [
    ("student_id", lambda: mod.generate_student_id("John", "Smith", SCHOOL,
                                                   student_info=info)),
    ("enrollment_letter", lambda: mod.generate_enrollment_letter("John", "Smith", SCHOOL, "2003-05-15",
                                                                student_info=info, output_format="png")),
    ("transcript", lambda: mod.generate_transcript("John", "Smith", SCHOOL, "2003-05-15",
                                                   student_info=info, output_format="png")),
    ("class_schedule", lambda: mod.generate_class_schedule("John", "Smith", SCHOOL,
                                                           student_info=info, output_format="png")),
    ("tuition_receipt", lambda: mod.generate_tuition_receipt("John", "Smith", SCHOOL, "2003-05-15",
                                                             student_info=info, output_format="png")),
]

print(f"school : {SCHOOL}")
print(f"resolved: {uni.key if uni else 'NOT IN REGISTRY'}")
print(f"student ID: {info.student_id}")
print(f"outdir : {OUT}")
for name, fn in jobs:
    try:
        data = fn()
        path = OUT / f"{name}.png"
        path.write_bytes(data)
        print(f"  {name:<18} {len(data):>9,} bytes  {path.name}")
    except Exception as exc:                                  # noqa: BLE001
        print(f"  {name:<18} FAILED {type(exc).__name__}: {exc}")
