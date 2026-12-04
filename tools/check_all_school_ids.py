"""校验：所有登记学校的学号都能按 registry 正则生成，且同一订单号可复现。"""
from __future__ import annotations

import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "tools"))

import make_pack_for_order as mk  # noqa: E402
from utils import university_registry as ureg  # noqa: E402

VID = "TESTORDER0000000000000001"


def main() -> int:
    fails = []
    for key in ureg.all_keys():
        spec = ureg.get(key)
        try:
            a = mk.identity_for(VID, key)
            b = mk.identity_for(VID, key)
            ok = bool(re.fullmatch(spec.student_id_regex, a["student_id"]))
            stable = (a["student_id"], a["email"], a["first"], a["last"]) == \
                     (b["student_id"], b["email"], b["first"], b["last"])
            print("{:10} sid={:12} re={:12} match={} stable={} {}".format(
                key, a["student_id"], spec.student_id_regex, ok, stable, a["email"]))
            if not ok:
                fails.append(f"{key} 学号不匹配 {spec.student_id_regex}")
            if not stable:
                fails.append(f"{key} 不是确定性派生")
        except BaseException as exc:                    # noqa: BLE001
            print("{:10} FAIL {}: {}".format(key, type(exc).__name__, exc))
            fails.append(f"{key}: {type(exc).__name__}: {exc}")

    print()
    if fails:
        print("[FAIL]")
        for f in fails:
            print("  -", f)
        return 1
    print("[PASS] 全部 {} 所学校的学号都可生成且可复现".format(len(ureg.all_keys())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
