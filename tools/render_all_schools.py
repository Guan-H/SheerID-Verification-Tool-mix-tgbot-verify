"""Render the full document set for every registry school and assert the wiring holds.

    & .\\venv\\Scripts\\python.exe tools\render_all_schools.py

Writes one-verify-tool/test_output/final/<key>/<doc>.png and reports, per school,
which documents carried a registry-derived seal (non-white pixels inside the seal
box) and whether the student ID matched the school's regex.
"""

from __future__ import annotations

import importlib.util
import io
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

from utils import university_registry as ureg

OUT = BASE / "one-verify-tool" / "test_output" / "final"
spec = importlib.util.spec_from_file_location(
    "one_verify_main", BASE / "one-verify-tool" / "main.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

FAILS: list[str] = []

for key in ureg.all_keys():
    uni = ureg.get(key)
    d = OUT / key
    d.mkdir(parents=True, exist_ok=True)
    info = mod.StudentInfo(first="John", last="Smith", school=uni.legal_name,
                           domain=uni.domain, dob="2003-05-15")
    if not re.fullmatch(uni.student_id_regex, info.student_id):
        FAILS.append(f"{key}: StudentInfo ID {info.student_id} !~ {uni.student_id_regex}")

    jobs = {
        "student_id": lambda: mod.generate_student_id("John", "Smith", uni.legal_name,
                                                      student_info=info),
        "enrollment_letter": lambda: mod.generate_enrollment_letter(
            "John", "Smith", uni.legal_name, "2003-05-15",
            student_info=info, output_format="png"),
        "transcript": lambda: mod.generate_transcript(
            "John", "Smith", uni.legal_name, "2003-05-15",
            student_info=info, output_format="png"),
        "class_schedule": lambda: mod.generate_class_schedule(
            "John", "Smith", uni.legal_name, student_info=info, output_format="png"),
        "tuition_receipt": lambda: mod.generate_tuition_receipt(
            "John", "Smith", uni.legal_name, "2003-05-15",
            student_info=info, output_format="png"),
    }

    row = [f"{key:<9} id={info.student_id:<10}"]
    for name, fn in jobs.items():
        try:
            data = fn()
            (d / f"{name}.png").write_bytes(data)
            im = Image.open(io.BytesIO(data)).convert("RGB")
            # A registry seal puts real ink somewhere in the lower-right third.
            h, w = im.height, im.width
            box = np.asarray(im.crop((int(w * 0.55), int(h * 0.30), w, int(h * 0.95))))
            inked = int((box.min(axis=2) < 215).sum())
            row.append(f"{name.split('_')[0]}={inked:>6}")
            if inked < 400:
                FAILS.append(f"{key}/{name}: only {inked} inked px in seal region")
        except Exception as exc:                              # noqa: BLE001
            row.append(f"{name.split('_')[0]}=ERR")
            FAILS.append(f"{key}/{name}: {type(exc).__name__}: {exc}")
    print("  ".join(row))

print()
if FAILS:
    print(f"[FAIL] {len(FAILS)} problem(s)")
    for f in FAILS:
        print("  -", f)
    raise SystemExit(1)
print(f"[PASS] {len(ureg.all_keys())} schools x 5 documents rendered with registry seals")
