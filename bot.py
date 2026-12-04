"""Telegram 机器人主程序"""
import logging
from functools import partial
from pathlib import Path

import httpx
from telegram.ext import Application, CommandHandler
from telegram.request import HTTPXRequest

from config import BOT_TOKEN
from database_mysql import Database
from handlers.user_commands import (
    start_command,
    about_command,
    help_command,
    balance_command,
    checkin_command,
    invite_command,
    use_command,
)
from handlers.verify_commands import (
    verify_command,
    verify2_command,
    verify3_command,
    verify4_command,
    verify6_command,
    getV4Code_command,
)
from handlers.status_commands import (
    status_command,
    school_command,
    us_command,
    jp_command,
    in_command,
)
from handlers.photo_commands import (
    addphoto_command,
    listphotos_command,
    delphoto_command,
)
from handlers.admin_commands import (
    addbalance_command,
    block_command,
    white_command,
    blacklist_command,
    genkey_command,
    listkeys_command,
    broadcast_command,
)
from utils.http_audit import install as install_http_audit

# 配置日志：同时写 stderr 和 logs/bot.log（后台“运行日志”页面读的就是 bot.log，
# 由 admin_web/app.py 的 LOG_FILE 指定），UTF-8 编码，追加写入不截断历史。
# force=True 必须加：handlers/ 里间接导入的 *_sheerid_verifier.py 在 import 阶段
# 各自调用过 logging.basicConfig()，根 logger 已有 handler，不加 force 这里会被静默忽略
# （症状就是后台日志页永远停在旧内容）。
_LOG_DIR = Path(__file__).resolve().parent / "logs"
_LOG_DIR.mkdir(parents=True, exist_ok=True)
_LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
logging.basicConfig(
    format=_LOG_FORMAT,
    level=logging.INFO,
    force=True,
    handlers=[
        logging.FileHandler(_LOG_DIR / "bot.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)

# httpx/httpcore 在 INFO 级别会打印完整请求 URL，而 Telegram 的 URL 里带着
# BOT_TOKEN（https://api.telegram.org/bot<TOKEN>/getMe）。日志一旦落到
# logs/bot.log，任何能看日志的人都能拿走 bot。压到 WARNING 即可阻断。
for _noisy in ("httpx", "httpcore", "telegram.ext.Application", "httpx._client"):
    logging.getLogger(_noisy).setLevel(logging.WARNING)


async def error_handler(update: object, context) -> None:
    """全局错误处理"""
    logger.exception("处理更新时发生异常: %s", context.error, exc_info=context.error)


def main():
    """主函数"""
    # 启用 httpx 请求审计（写入 logs/sherid_requests.jsonl，供管理后台查看）
    install_http_audit()

    # 初始化数据库
    db = Database()

    # 配置更稳定的 HTTP 请求设置
    # 增加超时时间和连接池大小，减少网络波动导致的错误
    request = HTTPXRequest(
        connection_pool_size=100,  # 增大连接池
        read_timeout=30.0,         # 读取超时 30 秒
        write_timeout=30.0,        # 写入超时 30 秒
        connect_timeout=30.0,      # 连接超时 30 秒
        pool_timeout=10.0,         # 连接池超时 10 秒
    )

    # 创建应用 - 启用并发处理，使用自定义请求配置
    application = (
        Application.builder()
        .token(BOT_TOKEN)
        .request(request)          # 🔥 使用自定义请求配置
        .concurrent_updates(True)  # 🔥 启用并发处理多个命令
        .build()
    )

    # 注册用户命令（使用 partial 传递 db 参数）
    application.add_handler(CommandHandler("start", partial(start_command, db=db)))
    application.add_handler(CommandHandler("about", partial(about_command, db=db)))
    application.add_handler(CommandHandler("help", partial(help_command, db=db)))
    application.add_handler(CommandHandler("balance", partial(balance_command, db=db)))
    application.add_handler(CommandHandler("qd", partial(checkin_command, db=db)))
    application.add_handler(CommandHandler("invite", partial(invite_command, db=db)))
    application.add_handler(CommandHandler("use", partial(use_command, db=db)))

    # 注册验证命令
    application.add_handler(CommandHandler("verify", partial(verify_command, db=db)))
    application.add_handler(CommandHandler("verify2", partial(verify2_command, db=db)))
    application.add_handler(CommandHandler("verify3", partial(verify3_command, db=db)))
    application.add_handler(CommandHandler("verify4", partial(verify4_command, db=db)))
    application.add_handler(CommandHandler("verify6", partial(verify6_command, db=db)))
    application.add_handler(CommandHandler("getV4Code", partial(getV4Code_command, db=db)))

    # 只读查询命令（不扣积分、不提交任何东西）
    application.add_handler(CommandHandler("status", partial(status_command, db=db)))
    application.add_handler(CommandHandler("school", partial(school_command, db=db)))

    # 线路切换（改 .env 的 5 个键 + 当前进程环境，即时生效）
    application.add_handler(CommandHandler("us", partial(us_command, db=db)))
    application.add_handler(CommandHandler("jp", partial(jp_command, db=db)))
    application.add_handler(CommandHandler("india", partial(in_command, db=db)))

    # 注册管理员命令
    application.add_handler(CommandHandler("addbalance", partial(addbalance_command, db=db)))
    application.add_handler(CommandHandler("block", partial(block_command, db=db)))
    application.add_handler(CommandHandler("white", partial(white_command, db=db)))
    application.add_handler(CommandHandler("blacklist", partial(blacklist_command, db=db)))
    application.add_handler(CommandHandler("genkey", partial(genkey_command, db=db)))
    application.add_handler(CommandHandler("listkeys", partial(listkeys_command, db=db)))
    application.add_handler(CommandHandler("broadcast", partial(broadcast_command, db=db)))

    # 注册照片池管理命令（管理员）
    application.add_handler(CommandHandler("addphoto", partial(addphoto_command, db=db)))
    application.add_handler(CommandHandler("listphotos", partial(listphotos_command, db=db)))
    application.add_handler(CommandHandler("delphoto", partial(delphoto_command, db=db)))

    # 注册错误处理器
    application.add_error_handler(error_handler)

    logger.info("机器人启动中...")
    application.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
