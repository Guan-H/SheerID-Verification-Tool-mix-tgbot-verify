"""管理后台启动入口

用法：
    python -m admin_web.run

使用 waitress 作为 WSGI 服务器（Windows 上更稳定，非调试模式）。
"""
import logging

from waitress import serve

from admin_web.app import ADMIN_WEB_HOST, ADMIN_WEB_PORT, app

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

if __name__ == "__main__":
    print(f"管理后台已启动: http://{ADMIN_WEB_HOST}:{ADMIN_WEB_PORT}")
    print("（仅本机可访问；如需外网访问请配置反向代理并确保密码强度）")
    serve(app, host=ADMIN_WEB_HOST, port=ADMIN_WEB_PORT, threads=8)
