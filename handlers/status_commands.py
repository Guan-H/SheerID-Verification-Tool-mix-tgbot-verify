"""/status 与 /school —— 只读的 SheerID 状态机解码器。

这两条命令不做任何提交、不扣积分、不改数据，只把平台公开接口返回的
真实状态渲染成人话。对应「只给个链接就知道现在卡在哪一步」那部分能力。

    /status <链接或 verificationId>     当前步骤 / 错误 / 驳回原因 / 剩余额度
    /school <校名>                     解析 SheerID 规范校名与 org id（防选错校区）

所有数据来自：
    GET https://services.sheerid.com/rest/v2/verification/{vid}
    GET https://services.sheerid.com/rest/v2/program/{pid}/organization?name=QUERY
"""
from __future__ import annotations

import logging
import os
import re
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import httpx
from telegram import Update
from telegram.ext import ContextTypes

logger = logging.getLogger(__name__)

SHEERID_BASE = "https://services.sheerid.com"
DEFAULT_PROGRAM_ID = "67c8c14f5f17a83b745e3f82"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36")

# 步骤 -> 中文
STEP_LABELS = {
    "collectStudentPersonalInfo": "① 填写学生个人信息",
    "sso": "② 学校 SSO 登录",
    "emailLoop": "③ 等邮箱确认",
    "docUpload": "④ 上传证明材料",
    "instantMatch": "④′ 即时匹配学校数据库",
    "pending": "⑤ 人工/机器审核中",
    "success": "✅ 已通过",
    "reward": "✅ 已通过（待发奖）",
    "complete": "✅ 已完成",
    "error": "❌ 已失败",
}

# errorIds -> 中文解释 + 可做什么
ERROR_LABELS = {
    "fraudRulesReject": ("被风控规则直接判定为欺诈，**不是文档问题**。"
                         "这一步发生在个人信息落库的瞬间，文档根本没被读取。"),
    "docReviewLimitExceeded": ("文档审核次数用尽（每单通常只有 2 次）。该单作废，只能重新开单。"),
    "DOCUMENT_LIKELY_FRAUD": ("文档被判为疑似伪造。可以换一份材料重传。"),
    "DOCUMENT_UNREADABLE": ("文档无法识别（太糊/裁切/非证件类）。"),
    "DOCUMENT_EXPIRED": ("文档过期。"),
    "DOCUMENT_NAME_MISMATCH": ("文档上的姓名与填写的不一致。"),
    "invalidCaptchaToken": ("人机校验 token 无效 —— 纯 API 提交必然踩这个，必须由浏览器提交。"),
    "notFound": ("单号不存在或已过期。"),
    "noVerification": ("接口认不出这个 verificationId：单号抄错、链接里少了字符，或这单已被清理。"),
    "troubleVerifying": ("SheerID 侧无法完成验证，通常伴随上面的具体原因。"),
}

DOC_LABELS = {
    "enrollment_verification": "在读证明",
    "tuition_receipt": "学费收据",
    "class_schedule": "课表",
    "student_id_card": "学生证",
    "transcript": "成绩单",
}

_VID_RE = re.compile(r"verificationId=([A-Za-z0-9_-]{8,64})")
_BARE_RE = re.compile(r"^[A-Za-z0-9_-]{16,40}$")


def parse_vid(arg: str) -> Optional[str]:
    """从链接或裸 id 里取 verificationId。"""
    if not arg:
        return None
    m = _VID_RE.search(arg)
    if m:
        return m.group(1)
    m = re.search(r"/verify/[A-Za-z0-9]{8,40}/([A-Za-z0-9_-]{8,64})", arg)
    if m:
        return m.group(1)
    arg = arg.strip()
    return arg if _BARE_RE.match(arg) else None


_MD_SPECIALS = re.compile(r"([_*`\[\]])")


def md(text: Any) -> str:
    """转义 Telegram Markdown 里的控制字符，避免动态内容把消息发崩。

    SheerID 返回的 `systemErrorMessage` / 文档状态 / 校名里可能出现 `_` `*`，
    直接塞进 parse_mode=Markdown 的消息会抛 BadRequest: can't parse entities。
    """
    return _MD_SPECIALS.sub(r"\\\1", str(text if text is not None else ""))


def _client() -> httpx.Client:
    proxy = os.getenv("SHEERID_PROXY", "").strip() or None
    return httpx.Client(
        proxy=proxy, timeout=25.0,
        headers={"User-Agent": UA, "Accept": "application/json, text/plain, */*",
                 "Origin": SHEERID_BASE,
                 "Referer": f"{SHEERID_BASE}/verify/{DEFAULT_PROGRAM_ID}/"},
    )


def fetch_state(vid: str) -> Optional[Dict[str, Any]]:
    try:
        with _client() as c:
            r = c.get(f"{SHEERID_BASE}/rest/v2/verification/{vid}")
        if r.status_code == 429:
            return {"_rate_limited": True}
        if r.status_code >= 400 and "verificationId" not in (r.text or ""):
            return None
        return r.json()
    except Exception as exc:  # noqa: BLE001
        logger.warning("fetch_state(%s) 失败: %s: %s", vid, type(exc).__name__, exc)
        return None


def _ts(ms: Any) -> str:
    """SheerID 的 created/updated 是 epoch 毫秒；也容忍 ISO 字符串（人工构造的样本）。"""
    try:
        return datetime.fromtimestamp(int(ms) / 1000, tz=timezone.utc).astimezone().strftime("%m-%d %H:%M:%S")
    except Exception:  # noqa: BLE001
        pass
    try:
        text = str(ms).strip().replace("Z", "+00:00")
        return datetime.fromisoformat(text).astimezone().strftime("%m-%d %H:%M:%S")
    except Exception:  # noqa: BLE001
        return "?"


def render_state(vid: str, d: Dict[str, Any]) -> str:
    """把 /rest/v2/verification/{vid} 的 JSON 渲染成中文报告。"""
    if d.get("_rate_limited"):
        return f"`{vid}`\n⚠️ 被限流（HTTP 429），SheerID 要求稍后再查。"

    step = d.get("currentStep") or "?"
    lines = [f"**单号** `{vid}`", f"**当前步骤** {STEP_LABELS.get(step, step)}  (`{step}`)"]

    if d.get("awaitingStep"):
        aw = d["awaitingStep"]
        lines.append(f"**正在等待** {STEP_LABELS.get(aw, aw)}  (`{aw}`)")

    errs = d.get("errorIds") or []
    if errs:
        lines.append("**错误** " + ", ".join(f"`{e}`" for e in errs))
        for e in errs:
            tip = ERROR_LABELS.get(e)
            if tip:
                lines.append(f"　→ {tip}")

    reasons = (d.get("lastResponse") or {}).get("rejectionReasons") or d.get("rejectionReasons") or []
    if reasons:
        lines.append("**驳回原因** " + ", ".join(f"`{r}`" for r in reasons))

    docs = (d.get("lastResponse") or {}).get("documents")
    if isinstance(docs, list) and docs:
        lines.append("**已提交材料**")
        for doc in docs[:6]:
            if not isinstance(doc, dict):
                continue
            dt = doc.get("documentType") or doc.get("type") or "?"
            lines.append(f"　· {DOC_LABELS.get(dt, dt)} `{dt}` status={doc.get('status') or doc.get('reviewStatus') or '?'}")
    elif step in ("docUpload", "pending"):
        lines.append("**已提交材料** 无（还没传上去）")

    extra = []
    if d.get("instantMatchAttempts") is not None:
        extra.append(f"即时匹配尝试 `{d['instantMatchAttempts']}`")
    if d.get("maxReviewTime"):
        extra.append(f"最长审核 `{d['maxReviewTime']}`")
    if d.get("estimatedReviewTime"):
        extra.append(f"预计审核 `{d['estimatedReviewTime']}`")
    if d.get("canResendEmailLoop"):
        extra.append("可重发确认邮件")
    if d.get("availableStatuses"):
        extra.append("可选身份 " + "/".join(d["availableStatuses"]))
    if extra:
        lines.append("**其它** " + " · ".join(extra))

    meta = [f"locale=`{d.get('locale')}`", f"country=`{d.get('country')}`"]
    if d.get("segment"):
        meta.append(f"segment=`{d['segment']}`")
    lines.append("**订单** " + " · ".join(meta))
    lines.append(f"**时间** 创建 {_ts(d.get('created'))} · 更新 {_ts(d.get('updated'))}")

    if step == "error":
        lines.append("\n结论：这单没法再前进，只能重新从 Google 那边开新单。")
    elif step == "docUpload":
        lines.append("\n结论：现在可以传新材料，直接发给我就行。")
    elif step == "emailLoop":
        lines.append("\n结论：等在收件箱点确认链接，或者我用浏览器自动点。")
    elif step in ("success", "reward", "complete"):
        lines.append("\n结论：已经过了。")
    return "\n".join(lines)


async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE, db=None) -> None:
    """`/status <链接或单号>` —— 只读查状态，不扣积分。"""
    msg = update.effective_message
    arg = " ".join(context.args or []).strip()
    if not arg:
        await msg.reply_text(
            "用法：`/status <SheerID 链接或单号>`\n"
            "例如：`/status https://services.sheerid.com/verify/<PROGRAM_ID>/?verificationId=<VID>`",
            parse_mode="Markdown",
        )
        return
    vid = parse_vid(arg)
    if not vid:
        await msg.reply_text("没从这段文字里认出 verificationId，请贴完整链接。")
        return

    note = await msg.reply_text(f"查询 `{vid}` …", parse_mode="Markdown")
    state = fetch_state(vid)
    if not state:
        await note.edit_text(f"`{vid}`\n查询失败（网络或接口异常），稍后重试。", parse_mode="Markdown")
        return
    await note.edit_text(render_state(vid, state), parse_mode="Markdown")
    logger.info("status 查询 %s -> step=%s", vid, (state or {}).get("currentStep"))


async def school_command(update: Update, context: ContextTypes.DEFAULT_TYPE, db=None) -> None:
    """`/school <校名>` —— 解析 SheerID 规范校名与 org id，避免选错校区。"""
    msg = update.effective_message
    query = " ".join(context.args or []).strip()
    if not query:
        await msg.reply_text(
            "用法：`/school Illinois Institute of Technology`\n"
            "会返回 SheerID 认的规范名（含 `(City, ST)`）和 org id。",
            parse_mode="Markdown",
        )
        return

    note = await msg.reply_text(f"查询院校 `{query}` …", parse_mode="Markdown")
    try:
        from utils.sheerid_org import resolve
    except Exception as exc:  # noqa: BLE001
        await note.edit_text(f"导入解析器失败：{type(exc).__name__}: {exc}")
        return

    try:
        cands = await __import__("asyncio").to_thread(resolve, query)
    except Exception as exc:  # noqa: BLE001
        await note.edit_text(f"查询失败：{type(exc).__name__}: {exc}")
        return
    if not cands:
        await note.edit_text(f"没查到 `{query}`，换个写法（用官方全名）再试。", parse_mode="Markdown")
        return

    lines = [f"**{query}** → {len(cands)} 个候选"]
    for c in cands[:8]:
        flag = "🇺🇸" if c["us"] else "⚠️"
        lines.append(f"{flag} `{c['score']:>6.1f}` id=`{c['id']}` {c['name']}")
    warn = [c for c in cands if not c["us"]]
    if warn:
        lines.append("\n⚠️ 标 ⚠️ 的是**非美国州**条目（如印度/加拿大校区）。"
                     "填表时若选中它们，就成了「美国名校 + 海外校区」的自相矛盾。")
    lines.append(f"\n应选：`{cands[0]['name']}`")
    await note.edit_text("\n".join(lines), parse_mode="Markdown")


# ---------------------------------------------------------------- 模式切换
# 美国线 / 日本线的差别只有 5 个环境变量。做成命令是为了避免「改了 .env
# 忘了重启」「手改 .env 把中文写成乱码」这两类事故（本项目已踩过一次：
# PowerShell 的 Set-Content 会把 UTF-8 中文写成 mojibake）。
_MODE_PRESETS: Dict[str, Dict[str, str]] = {
    "us": {
        "SHEERID_BROWSER_LOCALE": "en-US",
        "SHEERID_REGION": "US",
        "SHEERID_COUNTRY": "United States",
        "SHEERID_US_ONLY": "1",
        "SHEERID_SCHOOL": "",
    },
    "jp": {
        "SHEERID_BROWSER_LOCALE": "ja-JP",
        "SHEERID_REGION": "JP",
        "SHEERID_COUNTRY": "日本",
        "SHEERID_US_ONLY": "0",
        "SHEERID_SCHOOL": "立命館大学",
    },
    "in": {
        "SHEERID_BROWSER_LOCALE": "en-IN",
        "SHEERID_REGION": "IN",
        "SHEERID_COUNTRY": "India",
        "SHEERID_US_ONLY": "0",
        "SHEERID_SCHOOL": "Indian Institute of Technology Bombay",
    },
}

_MODE_NOTES = {
    "us": "美国线：53 所美国校池（US_ONLY=1 过滤后 45 所），校名需带 `(City, ST)`。",
    "jp": "日本线：16 所日本校池，材料走 `onestudent/jp_documents.py`（学生証 + 在学証明書 + 成績証明書 + 領収書，朱印付き）。",
    "in": "印度线：20 所印度校池，材料走 `onestudent/in_documents.py`（学生证 + Bonafide 在读证明 + Grade Card 成绩单 + Fee Receipt 卢比缴费单）。",
}


def _env_path():
    from pathlib import Path

    return Path(__file__).resolve().parent.parent / ".env"


def apply_mode(mode: str, env_path=None) -> Dict[str, str]:
    """把模式写入 .env（逐行替换，保留原顺序与其它键），同时更新当前进程环境。"""
    preset = _MODE_PRESETS[mode]
    path = env_path or _env_path()
    text = path.read_text(encoding="utf-8")
    out, seen = [], set()
    for line in text.splitlines():
        stripped = line.strip()
        key = None
        if "=" in stripped and not stripped.startswith("#"):
            key = stripped.split("=", 1)[0].strip()
        if key in preset:
            out.append(f"{key}={preset[key]}")
            seen.add(key)
        else:
            out.append(line)
    for key, value in preset.items():
        if key not in seen:
            out.append(f"{key}={value}")
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    os.environ.update(preset)
    logger.info("模式切到 %s：%s", mode, preset)
    return preset


async def _mode_command(update: Update, context: ContextTypes.DEFAULT_TYPE, mode: str) -> None:
    import asyncio

    msg = update.effective_message
    note = await msg.reply_text(f"切换 `{mode.upper()}` 模式 …", parse_mode="Markdown")
    try:
        preset = await asyncio.to_thread(apply_mode, mode)
    except Exception as exc:  # noqa: BLE001
        await note.edit_text(f"写入 .env 失败：{type(exc).__name__}: {exc}")
        return
    body = "\n".join(f"`{k}` = `{v or '(空)'}`" for k, v in preset.items())
    await note.edit_text(
        f"✅ 已切到 **{mode.upper()}** 模式（.env 与本进程环境都已更新，无需重启）\n\n"
        f"{body}\n\n{_MODE_NOTES[mode]}\n\n"
        "注意：订单的 `locale` 由**创建端浏览器**决定，这里改不了；"
        "要拿到 `ja`/`en` 的单，得在对应语言的浏览器里点开验证链接。",
        parse_mode="Markdown",
    )


async def us_command(update: Update, context: ContextTypes.DEFAULT_TYPE, db=None) -> None:
    """`/us` —— 切到美国线。"""
    await _mode_command(update, context, "us")


async def jp_command(update: Update, context: ContextTypes.DEFAULT_TYPE, db=None) -> None:
    """`/jp` —— 切到日本线。"""
    await _mode_command(update, context, "jp")


async def in_command(update: Update, context: ContextTypes.DEFAULT_TYPE, db=None) -> None:
    """`/india` —— 切到印度线。"""
    await _mode_command(update, context, "in")
