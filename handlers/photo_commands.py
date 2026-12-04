"""管理员照片池管理命令

照片池位于 data/photos/，/verify6 生成学生证时会按学生身份稳定挑一张贴图；
池子为空时学生证使用灰色剪影占位。
"""
import logging
from datetime import datetime
from pathlib import Path

from telegram import Update
from telegram.ext import ContextTypes

from config import ADMIN_USER_ID
from database_mysql import Database
from utils.checks import reject_group_command

logger = logging.getLogger(__name__)

PHOTO_DIR = Path(__file__).resolve().parent.parent / "data" / "photos"
PHOTO_EXTS = {".jpg", ".jpeg", ".png"}
MAX_LIST = 30


def _ensure_photo_dir() -> None:
    """确保照片池目录存在"""
    PHOTO_DIR.mkdir(parents=True, exist_ok=True)


def _list_photos():
    """返回照片池中所有图片文件（按文件名排序）"""
    if not PHOTO_DIR.is_dir():
        return []
    return sorted(
        p for p in PHOTO_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in PHOTO_EXTS
    )


async def _require_admin(update: Update, db: Database) -> bool:
    """校验群聊与管理员权限，不通过时已回复用户并返回 False"""
    if await reject_group_command(update):
        return False
    if update.effective_user.id != ADMIN_USER_ID:
        await update.message.reply_text("您没有权限使用此命令。")
        return False
    return True


async def addphoto_command(update: Update, context: ContextTypes.DEFAULT_TYPE, db: Database):
    """处理 /addphoto 命令 - 管理员把图片加入照片池

    用法：直接带图发送 /addphoto，或回复某张图片后发送 /addphoto。
    """
    if not await _require_admin(update, db):
        return

    message = update.message
    reply = message.reply_to_message

    file_id = None
    suffix = ".jpg"

    if message.photo:
        file_id = message.photo[-1].file_id
    elif message.document and message.document.mime_type in ("image/jpeg", "image/png"):
        file_id = message.document.file_id
        suffix = ".png" if message.document.mime_type == "image/png" else ".jpg"
    elif reply and reply.photo:
        file_id = reply.photo[-1].file_id
    elif reply and reply.document and reply.document.mime_type in ("image/jpeg", "image/png"):
        file_id = reply.document.file_id
        suffix = ".png" if reply.document.mime_type == "image/png" else ".jpg"

    if not file_id:
        await message.reply_text(
            "使用方法：发一张图片（或回复某张图片）后发送 /addphoto\n\n"
            "示例：\n"
            "1️⃣ 直接把照片发给机器人，再回复它发送 /addphoto\n"
            "2️⃣ 发送照片时附带说明文字 /addphoto\n\n"
            "建议使用 AI 生成的虚拟人像，避免真人照片。"
        )
        return

    _ensure_photo_dir()

    try:
        tg_file = await context.bot.get_file(file_id)
        name = f"photo_{datetime.now():%Y%m%d_%H%M%S}_{file_id[-6:]}{suffix}"
        dest = PHOTO_DIR / name
        await tg_file.download_to_drive(str(dest))

        count = len(_list_photos())
        logger.info("管理员 %s 添加照片: %s", update.effective_user.id, dest)
        await message.reply_text(
            f"✅ 已加入照片池：{name}\n"
            f"当前共 {count} 张照片。\n\n"
            "下次 /verify6 生成学生证时会分配使用，可用 /listphotos 查看。"
        )
    except Exception as e:
        logger.error("保存照片失败: %s", e)
        await message.reply_text("❌ 保存照片失败，请稍后重试。")


async def listphotos_command(update: Update, context: ContextTypes.DEFAULT_TYPE, db: Database):
    """处理 /listphotos 命令 - 管理员查看照片池"""
    if not await _require_admin(update, db):
        return

    photos = _list_photos()

    if not photos:
        await update.message.reply_text(
            "🖼 照片池为空。\n\n"
            "发一张图片后发送 /addphoto 即可添加。\n"
            "不添加也能用，学生证会使用灰色剪影占位。"
        )
        return

    msg = f"🖼 照片池（共 {len(photos)} 张）：\n\n"
    for i, path in enumerate(photos[:MAX_LIST], 1):
        size_kb = max(1, path.stat().st_size // 1024)
        msg += f"{i}. {path.name}（{size_kb} KB）\n"
    if len(photos) > MAX_LIST:
        msg += f"\n（仅显示前 {MAX_LIST} 张）"

    msg += "\n删除：/delphoto <序号或文件名>"
    await update.message.reply_text(msg)


async def delphoto_command(update: Update, context: ContextTypes.DEFAULT_TYPE, db: Database):
    """处理 /delphoto 命令 - 管理员删除照片池中的照片"""
    if not await _require_admin(update, db):
        return

    if not context.args:
        await update.message.reply_text(
            "使用方法: /delphoto <序号或文件名>\n\n"
            "先用 /listphotos 查看序号，例如：\n"
            "/delphoto 2\n"
            "/delphoto photo_20261130_165951_abc123.jpg"
        )
        return

    photos = _list_photos()
    if not photos:
        await update.message.reply_text("照片池为空，没有可删除的照片。")
        return

    arg = context.args[0].strip()
    target = None

    if arg.isdigit():
        index = int(arg)
        if 1 <= index <= len(photos):
            target = photos[index - 1]
    else:
        for path in photos:
            if path.name == arg:
                target = path
                break

    if target is None:
        await update.message.reply_text("未找到该照片，请先用 /listphotos 查看序号。")
        return

    try:
        target.unlink()
        remaining = len(_list_photos())
        await update.message.reply_text(
            f"✅ 已删除：{target.name}\n照片池剩余 {remaining} 张。"
        )
    except Exception as e:
        logger.error("删除照片失败: %s", e)
        await update.message.reply_text("❌ 删除失败，请稍后重试。")
