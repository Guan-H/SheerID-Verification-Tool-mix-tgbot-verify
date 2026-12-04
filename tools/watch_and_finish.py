"""盯单：等用户手动点完确认邮件 → 立刻接管上传 → 轮询到终态。

用法：
    python tools/watch_and_finish.py --vid <verificationId> [--minutes 15] [--interval 4]

为什么要单独一个脚本：手动模式下浏览器会话已关闭，用户点链接的动作在我们进程之外，
只能靠 REST 状态轮询感知。一旦 currentStep 从 emailLoop 变成 docUpload，就说明
确认链接已被打开，此时才能调 finish_after_manual_confirm() 上传物料。
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))


def load_env() -> None:
    p = BASE / ".env"
    if not p.exists():
        return
    for raw in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


def state(vid: str) -> dict:
    import httpx
    proxy = os.getenv("SHEERID_PROXY", "").strip() or None
    with httpx.Client(timeout=25, trust_env=False, proxy=proxy,
                      headers={"Origin": "https://services.sheerid.com",
                               "Referer": "https://services.sheerid.com/"}) as c:
        r = c.get(f"https://services.sheerid.com/rest/v2/verification/{vid}")
    if r.status_code != 200:
        return {"currentStep": f"HTTP {r.status_code}", "_raw": r.text[:200]}
    return r.json()


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vid", required=True)
    ap.add_argument("--minutes", type=float, default=15.0)
    ap.add_argument("--interval", type=float, default=4.0)
    a = ap.parse_args()

    load_env()
    vid = a.vid
    deadline = time.monotonic() + a.minutes * 60
    seen = None
    print(f"[watch] 盯单 {vid}，最多 {a.minutes:.0f} 分钟", flush=True)

    while time.monotonic() < deadline:
        d = state(vid)
        step = d.get("currentStep")
        if step != seen:
            ts = time.strftime("%H:%M:%S")
            print(f"[{ts}] step={step} errors={d.get('errorIds')} "
                  f"docs={len((d.get('lastResponse') or {}).get('documents') or [])}",
                  flush=True)
            seen = step

        if step == "error":
            print(f"[watch] 单已失败：{d.get('errorIds')} "
                  f"{d.get('systemErrorMessage') or ''}", flush=True)
            return 2

        if step in ("docUpload", "pending"):
            print("[watch] 确认已生效，开始上传物料…", flush=True)
            from onestudent.sheerid_verifier import GeminiStudentVerifier
            v = GeminiStudentVerifier(vid)
            res = await v.finish_after_manual_confirm()
            print("[watch] finish_after_manual_confirm ->",
                  json.dumps(res, ensure_ascii=False)[:1200], flush=True)
            if not res.get("success"):
                return 3
            pol = await v.poll_status(attempts=20, interval=15.0)
            print("[watch] 终态 ->", json.dumps(pol, ensure_ascii=False)[:1200],
                  flush=True)
            return 0

        if step == "success":
            print("[watch] 已经成功，无需操作", flush=True)
            return 0

        await asyncio.sleep(a.interval)

    print("[watch] 超时，单仍停在", seen, flush=True)
    return 4


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
