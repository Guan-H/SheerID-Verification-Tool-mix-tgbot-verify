"""全局 httpx 请求审计

在机器人启动时调用 install()，之后所有 httpx.Client / httpx.AsyncClient 发出的
请求（含各模块的 SheerID 调用与 S3 上传）都会写入 logs/sherid_requests.jsonl。

不记录 query string，避免 S3 预签名凭证落盘。
"""
import logging
import re
import time

import httpx

from .request_log import log_request

logger = logging.getLogger(__name__)

_VID_PATH_RE = re.compile(r"verification/([a-f0-9]{24})", re.IGNORECASE)
_VID_QUERY_RE = re.compile(r"verificationId=([a-f0-9]{24})", re.IGNORECASE)
_BOT_TOKEN_RE = re.compile(r"bot\d+:[A-Za-z0-9_-]+")

# 只审计验证相关主机，避免把 Telegram API / 其它第三方请求（含 token）写进日志
_AUDIT_HOSTS = ("sheerid.com", "amazonaws.com", "cloudfront.net")

_installed = False
_orig_client_send = None
_orig_async_send = None


def _audited_host(host: str) -> bool:
    host = (host or "").lower()
    return any(host == h or host.endswith("." + h) for h in _AUDIT_HOSTS)


def _describe(request):
    url = request.url
    if not _audited_host(url.host):
        return None
    vid = ""
    raw = str(request.url)
    match = _VID_PATH_RE.search(raw) or _VID_QUERY_RE.search(raw)
    if match:
        vid = match.group(1)
    path = url.path or "/"
    if path.startswith("/rest/v2/"):
        path = path[len("/rest/v2"):]
    endpoint = f"{url.host}{path}"
    endpoint = _BOT_TOKEN_RE.sub("bot<redacted>", endpoint)
    return vid, endpoint


def _record(request, status: int, elapsed_ms: float, snippet: str = "") -> None:
    try:
        described = _describe(request)
        if not described:
            return
        vid, endpoint = described
        log_request(vid, request.method, endpoint, status, elapsed_ms, snippet)
    except Exception as exc:  # pragma: no cover
        logger.debug("请求审计失败: %s", exc)


def _snippet(resp) -> str:
    if resp.status_code < 400:
        return ""
    try:
        return resp.text[:500]
    except Exception:
        return ""


def install() -> None:
    """幂等安装 httpx 审计钩子。"""
    global _installed, _orig_client_send, _orig_async_send
    if _installed:
        return

    _orig_client_send = httpx.Client.send

    def send(self, request, **kwargs):
        started = time.perf_counter()
        try:
            resp = _orig_client_send(self, request, **kwargs)
        except Exception as exc:
            _record(request, -1, (time.perf_counter() - started) * 1000, str(exc)[:500])
            raise
        _record(
            request, resp.status_code,
            (time.perf_counter() - started) * 1000, _snippet(resp),
        )
        return resp

    httpx.Client.send = send

    _orig_async_send = httpx.AsyncClient.send

    async def async_send(self, request, **kwargs):
        started = time.perf_counter()
        try:
            resp = await _orig_async_send(self, request, **kwargs)
        except Exception as exc:
            _record(request, -1, (time.perf_counter() - started) * 1000, str(exc)[:500])
            raise
        _record(
            request, resp.status_code,
            (time.perf_counter() - started) * 1000, _snippet(resp),
        )
        return resp

    httpx.AsyncClient.send = async_send
    _installed = True
    logger.info("httpx 请求审计已启用 -> logs/sherid_requests.jsonl")


def uninstall() -> None:  # pragma: no cover - 便于测试
    global _installed
    if not _installed:
        return
    httpx.Client.send = _orig_client_send
    httpx.AsyncClient.send = _orig_async_send
    _installed = False
