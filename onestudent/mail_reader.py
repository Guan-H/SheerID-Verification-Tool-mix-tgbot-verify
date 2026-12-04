"""
Gmail IMAP 读信：等待 SheerID 的邮箱确认链接

SheerID 在 emailLoop 步骤会给提交的邮箱发一封确认邮件（发件人 verify@sheerid.com），
点开邮件里的链接才能继续。本模块用 IMAP 轮询收件箱，取出最新一封 SheerID 邮件里的链接。

.env 需要:
    GMAIL_USER=xxx@gmail.com
    GMAIL_APP_PASSWORD=16位应用专用密码   # Google 账号 -> 两步验证 -> 应用专用密码
"""
from __future__ import annotations

import asyncio
import email
import imaplib
import logging
import os
import re
from typing import List, Optional

logger = logging.getLogger(__name__)

IMAP_HOST = "imap.gmail.com"
IMAP_PORT = 993
SHEERID_SENDER = "verify@sheerid.com"
LINK_RE = re.compile(r"https://(?:services|my)\.sheerid\.com/[^\s\"'<>\\)\]]+")


def _extract_link(raw_bytes: bytes) -> Optional[str]:
    msg = email.message_from_bytes(raw_bytes)
    for part in msg.walk():
        ctype = part.get_content_type()
        if ctype not in ("text/plain", "text/html"):
            continue
        try:
            payload = part.get_payload(decode=True) or b""
            charset = part.get_content_charset() or "utf-8"
            body = payload.decode(charset, "ignore")
        except Exception:  # noqa: BLE001
            continue
        # 先找带 emailToken 的确认链接（真正能推进 emailLoop 的那种）
        for match in LINK_RE.finditer(body):
            link = match.group(0).rstrip(".,)").replace("&amp;", "&")
            if "emailToken=" in link:
                return link
        match = LINK_RE.search(body)
        if match:
            return match.group(0).rstrip(".,)").replace("&amp;", "&")
    return None


def _list_sheerid_ids(user: str, password: str) -> List[bytes]:
    """列出收件箱里所有 SheerID 邮件 id（用于建立基线，避免读到旧邮件）。"""
    with imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT) as conn:
        conn.login(user, password)
        conn.select("INBOX")
        typ, data = conn.search(None, f'(FROM "{SHEERID_SENDER}")')
        if typ != "OK" or not data or not data[0]:
            return []
        return data[0].split()


def _fetch_latest_sheerid_link(user: str, password: str,
                               scan: int = 8,
                               exclude_ids: Optional[set] = None,
                               expect_vid: Optional[str] = None,
                               require_token: bool = True) -> Optional[str]:
    with imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT) as conn:
        conn.login(user, password)
        conn.select("INBOX")
        typ, data = conn.search(None, f'(FROM "{SHEERID_SENDER}")')
        if typ != "OK" or not data or not data[0]:
            return None
        ids = data[0].split()[-scan:]
        if expect_vid is None:
            ids = [i for i in ids if not exclude_ids or i not in exclude_ids]
        for mail_id in reversed(ids):
            typ, msg_data = conn.fetch(mail_id, "(RFC822)")
            if typ != "OK" or not msg_data:
                continue
            for item in msg_data:
                if isinstance(item, tuple) and len(item) > 1:
                    link = _extract_link(item[1])
                    if not link:
                        continue
                    if require_token and "emailToken=" not in link:
                        # 「Verification update」这类通知邮件没有 emailToken，点开也推进不了流程
                        continue
                    if expect_vid and f"verificationId={expect_vid}" not in link:
                        continue
                    return link
    return None


def fetch_recent_sheerid_messages(limit: int = 8) -> List[dict]:
    """读取收件箱里最近的 SheerID 邮件（发件人 / 标题 / 时间 / 链接），用于排查与汇报。"""
    user = os.getenv("GMAIL_USER", "").strip()
    password = os.getenv("GMAIL_APP_PASSWORD", "").strip().replace(" ", "")
    if not user or not password:
        return []
    from email.header import decode_header, make_header

    out: List[dict] = []
    with imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT) as conn:
        conn.login(user, password)
        conn.select("INBOX", readonly=True)
        typ, data = conn.search(None, f'(FROM "{SHEERID_SENDER}")')
        if typ != "OK" or not data or not data[0]:
            return []
        for mail_id in data[0].split()[-limit:][::-1]:
            typ, raw = conn.fetch(mail_id, "(RFC822)")
            if typ != "OK" or not raw or not isinstance(raw[0], tuple):
                continue
            msg = email.message_from_bytes(raw[0][1])
            subject = str(make_header(decode_header(msg.get("Subject") or "")))
            link = _extract_link(raw[0][1]) or ""
            vid = ""
            match = re.search(r"verificationId=([0-9a-f]{24})", link)
            if match:
                vid = match.group(1)
            out.append(
                {
                    "id": mail_id.decode(),
                    "date": msg.get("Date", ""),
                    "subject": subject,
                    "verification_id": vid,
                    "has_token": "emailToken=" in link,
                    "link": link,
                }
            )
    return out


async def wait_for_sheerid_link(timeout: float = 300.0,
                                poll_interval: float = 8.0,
                                verification_id: Optional[str] = None) -> Optional[str]:
    """轮询 Gmail 收件箱，等待 SheerID 确认邮件并返回其中的链接。"""
    user = os.getenv("GMAIL_USER", "").strip()
    password = os.getenv("GMAIL_APP_PASSWORD", "").strip().replace(" ", "")
    if not user or not password:
        logger.warning("GMAIL_USER / GMAIL_APP_PASSWORD 未配置，跳过读信")
        return None

    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    attempt = 0

    # 有 verification_id 时直接按链接里的 verificationId 匹配，无需基线（更可靠：
    # 邮件可能在提交后几秒内就到，晚于等待开始会导致基线过滤误伤本封邮件）
    baseline_ids: set = set()
    if verification_id:
        logger.info("按 verificationId 匹配邮件：%s", verification_id)
    else:
        try:
            baseline_ids = set(await asyncio.to_thread(_list_sheerid_ids, user, password))
            logger.info("邮箱基线：已有 %s 封 SheerID 邮件（将被忽略）", len(baseline_ids))
        except Exception as exc:  # noqa: BLE001
            logger.warning("建立邮箱基线失败: %s: %s", type(exc).__name__, exc)
            baseline_ids = set()

    while loop.time() < deadline:
        attempt += 1
        try:
            link = await asyncio.to_thread(_fetch_latest_sheerid_link, user, password,
                                           exclude_ids=baseline_ids,
                                           expect_vid=verification_id,
                                           require_token=True)
        except Exception as exc:  # noqa: BLE001
            logger.warning("IMAP 读取失败(第 %s 次): %s: %s", attempt,
                           type(exc).__name__, exc)
            link = None
        if link:
            logger.info("收到 SheerID 确认邮件，链接: %s", link[:100])
            return link
        logger.info("等待 SheerID 邮件… 第 %s 次", attempt)
        await asyncio.sleep(poll_interval)
    logger.warning("等待 SheerID 确认邮件超时 %.0fs", timeout)
    return None
