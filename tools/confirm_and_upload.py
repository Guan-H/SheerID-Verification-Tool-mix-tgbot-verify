"""确认邮箱链接 + 上传全部材料，一步走完。

顺序（顺序错了会白烧额度）：
  1) POST /step/emailLoop {"emailToken": ...}   ← 真正推进状态机的动作
     （只 GET 那个链接不推进，实测过）
  2) finish_after_manual_confirm()              ← 项目自带，扫 data/docs/<vid>/
                                                   逐个 docUpload → PUT S3 → completeDocUpload
  3) 轮询终态

用法：
    python tools/confirm_and_upload.py --vid <vid> --token <emailToken>
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def load_env() -> None:
    p = ROOT / ".env"
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vid", required=True)
    ap.add_argument("--token", required=True)
    ap.add_argument("--poll", type=int, default=15)
    ap.add_argument("--interval", type=float, default=20.0)
    a = ap.parse_args()

    load_env()
    os.environ.pop("SHEERID_PROXY", None)   # 3067 没监听，别让它拖死请求

    from one import config
    from one.sheerid_verifier import SheerIDVerifier
    from onestudent.sheerid_verifier import GeminiStudentVerifier

    base = config.SHEERID_BASE_URL
    v = SheerIDVerifier(a.vid)

    print("=" * 70)
    data, _ = v._sheerid_request("GET", f"{base}/rest/v2/verification/{a.vid}")
    print("before step :", (data or {}).get("currentStep"))
    if (data or {}).get("currentStep") not in ("emailLoop", "docUpload"):
        print("!! 不是 emailLoop/docUpload，先别动：", (data or {}).get("currentStep"))
        return 2

    print(f"\n[1/2] POST step/emailLoop  token={a.token}")
    data, code = v._sheerid_request(
        "POST", f"{base}/rest/v2/verification/{a.vid}/step/emailLoop",
        {"emailToken": str(a.token)})
    step = (data or {}).get("currentStep")
    print(f"  HTTP {code}  -> currentStep={step}  errorIds={(data or {}).get('errorIds')}")
    if step != "docUpload":
        print("\n---- 返回体 ----")
        print(json.dumps(data, ensure_ascii=False, indent=2)[:1500])
        print("\n!! 没进 docUpload，停止（不浪费文档额度）")
        return 3

    print("\n[2/2] 上传 data/docs/ 下全部材料")
    g = GeminiStudentVerifier(a.vid)
    result = await g.finish_after_manual_confirm()
    print("\n---- finish_after_manual_confirm ----")
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str)[:2000])

    print(f"\n[3/3] 轮询 {a.poll} 次，每 {a.interval}s")
    seen = None
    for i in range(a.poll):
        await asyncio.sleep(a.interval)
        d, _ = v._sheerid_request("GET", f"{base}/rest/v2/verification/{a.vid}")
        d = d or {}
        cur = d.get("currentStep")
        print(f"  #{i+1} step={cur} errors={d.get('errorIds')} "
              f"reasons={d.get('rejectionReasons')} updated={d.get('updated')}")
        if cur != seen:
            seen = cur
        if cur in ("success", "error", "reward", "complete"):
            print("\n==== 终态 ====")
            print(json.dumps(d, ensure_ascii=False, indent=2)[:2000])
            break
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
