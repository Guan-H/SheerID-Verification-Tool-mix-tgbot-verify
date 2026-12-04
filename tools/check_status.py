"""命令行查一单 SheerID 认证的状态/进度（不经过 Telegram，也不需要登录后台）。

用法：
    python tools/check_status.py "https://services.sheerid.com/verify/<PROGRAM_ID>/?verificationId=<VID>"
    python tools/check_status.py <VID>
    python tools/check_status.py <VID> --json      # 原始字段，排查用
    python tools/check_status.py <VID> --watch 60  # 每 60 秒刷一次，step 变化时提示

数据源与机器人 `/status` 完全同一条：
    GET https://services.sheerid.com/rest/v2/verification/{vid}
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

from handlers.status_commands import (  # noqa: E402
    STEP_LABELS,
    fetch_state,
    parse_vid,
    render_state,
)


def one(vid: str, as_json: bool) -> str:
    state = fetch_state(vid)
    if state is None:
        return (f"[{vid}] 查询失败：网络不通、代理没配，或这单已过期被清理。\n"
                f"  排查：.env 里 SHEERID_PROXY 是否需要；再试 /status 里的同一条接口。")
    if state.get("_rate_limited"):
        return f"[{vid}] 被限流（HTTP 429），等 1-2 分钟再查。"
    if as_json:
        return json.dumps(state, ensure_ascii=False, indent=2)
    return render_state(vid, state)


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    if not args:
        print(__doc__)
        return 2
    vid = parse_vid(args[0])
    if not vid:
        print(f"没从 {args[0]!r} 里认出 verificationId（链接形如 "
              f"https://services.sheerid.com/verify/<PROGRAM_ID>/?verificationId=<VID>）")
        return 2

    watch = 0
    for i, a in enumerate(sys.argv[1:]):
        if a == "--watch":
            watch = int(sys.argv[2 + i]) if len(sys.argv) > 2 + i else 60

    text = one(vid, "--json" in flags)
    print(text)
    if not watch:
        return 0

    try:
        last = None
        while True:
            time.sleep(watch)
            state = fetch_state(vid) or {}
            step = state.get("currentStep")
            stamp = time.strftime("%H:%M:%S")
            if step != last:
                print(f"[{stamp}] step={step} ({STEP_LABELS.get(step, step)})")
                last = step
            else:
                print(f"[{stamp}] step={step} 无变化")
            if step in ("success", "reward", "complete", "error"):
                print(render_state(vid, state))
                return 0
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
