"""SheerID 请求日志（JSONL）

每条请求写一行 JSON 到 logs/sherid_requests.jsonl，供 Web 管理后台读取展示。
文件超过 5MB 自动轮转为 .1，只保留一份备份。
"""
import json
import logging
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
LOG_FILE = BASE_DIR / "logs" / "sherid_requests.jsonl"
MAX_BYTES = 5 * 1024 * 1024


def log_request(
    verification_id: str,
    method: str,
    endpoint: str,
    status: int,
    elapsed_ms: float,
    snippet: Optional[str] = None,
) -> None:
    """追加一条请求日志；任何异常都不影响主流程。"""
    try:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        if LOG_FILE.is_file() and LOG_FILE.stat().st_size > MAX_BYTES:
            try:
                os.replace(LOG_FILE, LOG_FILE.with_name(LOG_FILE.name + ".1"))
            except OSError:
                pass
        record = {
            "ts": datetime.now().isoformat(timespec="seconds"),
            "vid": verification_id or "",
            "method": (method or "").upper(),
            "endpoint": endpoint or "",
            "status": int(status),
            "ms": round(float(elapsed_ms), 1),
            "error": (snippet or "").strip()[:500],
        }
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except Exception as exc:  # pragma: no cover - 日志失败不影响认证
        logger.warning("写入请求日志失败: %s", exc)
