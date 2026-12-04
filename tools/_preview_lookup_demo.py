"""起一个临时后台实例（只在本机 8898 端口，仅用于截图/演示）：
把 fetch_state 换成固定 fixture，好看到「实时查进度」面板的成功态长什么样。

    python tools/_preview_lookup_demo.py       # 前台起服务，Ctrl+C 结束
"""
from __future__ import annotations

import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import handlers.status_commands as sc  # noqa: E402
from tools._check_lookup_render import FIXTURE, FIXTURE_VID  # noqa: E402

sc.fetch_state = lambda vid: FIXTURE if vid == FIXTURE_VID else None  # type: ignore[assignment]

from admin_web.app import app  # noqa: E402

if __name__ == "__main__":
    print(f"demo on http://127.0.0.1:8898/verifications?vid={FIXTURE_VID}")
    app.run(host="127.0.0.1", port=8898, debug=False, use_reloader=False)
