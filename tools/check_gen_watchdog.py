"""看门狗单位检查：running 超过 GEN_JOB_MAX 的任务必须被判成 error，不能让页面空转。"""
from __future__ import annotations

import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import admin_web.app as A  # noqa: E402


def main() -> int:
    fails = []
    jid = A._job_new("us", 4, {"school": "mit", "kind": "us", "docs": ["class_schedule"]})
    snap = A._job_snapshot(jid)
    print("fresh  ->", snap["state"], snap["current"], snap["total"])
    if snap["state"] != "running":
        fails.append("新任务不是 running")

    # 把开始时间拨回 GEN_JOB_MAX+5 秒
    with A.GEN_JOBS_LOCK:
        A.GEN_JOBS[jid]["started"] = time.time() - (A.GEN_JOB_MAX + 5)
    snap = A._job_snapshot(jid)
    print("aged   ->", snap["state"], snap["current"], snap["errors"])
    if snap["state"] != "error":
        fails.append("超时任务未被判失败")
    if not any("Timeout" in e for e in snap["errors"]):
        fails.append("超时原因没写进 errors")

    # 未知 id
    if A._job_snapshot("ffffffffffff") is not None:
        fails.append("未知 job 应返回 None")

    with A.GEN_JOBS_LOCK:
        A.GEN_JOBS.pop(jid, None)

    if fails:
        print("\n[FAIL]")
        for f in fails:
            print("  -", f)
        return 1
    print("\n[PASS] 看门狗 3/3")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
