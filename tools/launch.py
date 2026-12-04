"""Detached process launcher for the project (Windows-safe replacement for Start-Process).

Why this exists: PowerShell's Start-Process silently no-ops in some sandboxed /
non-interactive hosts, and children die with the parent terminal. This launcher
starts each service as a DETACHED_PROCESS so it survives the shell, appends its
output to logs/<service>.console.log, and reports whether it stayed alive.

Usage:
    python tools/launch.py bot            start the Telegram bot
    python tools/launch.py web            start the admin web (waitress)
    python tools/launch.py all            both
    python tools/launch.py status         what is running
    python tools/launch.py stop [--all]   stop services (--all also stops MariaDB)
"""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
LOGS = BASE / "logs"
# pythonw.exe 是 GUI 子系统程序：不附加控制台、不弹黑窗口，关闭终端也不会
# 向它投递 CTRL_CLOSE_EVENT。venv 的 shim 会用同名 base 解释器（pythonw.exe）
# 启动真正的服务，所以 shim 和 base 两程都不会有可见窗口。
_SHIM_PYW = BASE / "venv" / "Scripts" / "pythonw.exe"
PY = _SHIM_PYW if _SHIM_PYW.exists() else BASE / "venv" / "Scripts" / "python.exe"
DETACHED = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP

try:
    from dotenv import load_dotenv
    load_dotenv(BASE / ".env")
except Exception:  # noqa: BLE001
    pass

WEB_PORT = int(os.getenv("ADMIN_WEB_PORT", "8899"))
DB_PORT = int(os.getenv("MYSQL_PORT", "3307"))

SERVICES = {
    "bot": {"args": ["bot.py"], "match": "bot.py"},
    "web": {"args": ["-m", "admin_web.run"], "match": "admin_web.run"},
}


def port_open(port: int, host: str = "127.0.0.1") -> bool:
    s = socket.socket()
    s.settimeout(0.8)
    try:
        s.connect((host, port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def find(service: str):
    """Matched processes, excluding launcher shims whose parent is also matched.

    This project's venv was built with virtualenv: `venv\\Scripts\\python.exe` is a
    launcher that spawns the base interpreter as a child, so every service shows up
    twice (shim + real interpreter) and only one of them actually runs the logic.
    """
    import psutil

    needle = SERVICES[service]["match"]
    matched = []
    for proc in psutil.process_iter(["pid", "ppid", "name", "cmdline"]):
        try:
            cmd = " ".join(proc.info.get("cmdline") or [])
        except Exception:  # noqa: BLE001
            continue
        if needle in cmd and "launch.py" not in cmd:
            matched.append(proc)
    pids = {p.pid for p in matched}
    return [p for p in matched if p.info.get("ppid") not in pids]


def start(service: str) -> int:
    if service == "web" and port_open(WEB_PORT):
        print(f"  web already listening on {WEB_PORT}")
        return 0
    existing = find(service)
    if existing:
        print(f"  {service} already running (pid {existing[0].pid})")
        return 0
    LOGS.mkdir(parents=True, exist_ok=True)
    log_path = LOGS / f"{service}.console.log"
    env = dict(os.environ)
    env.update(PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONUNBUFFERED="1")
    with open(log_path, "ab") as fh:
        proc = subprocess.Popen(
            [str(PY), *SERVICES[service]["args"]],
            cwd=str(BASE),
            stdout=fh,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            env=env,
            creationflags=DETACHED,
            close_fds=True,
        )
    deadline = time.time() + 20
    while time.time() < deadline:
        time.sleep(0.5)
        if proc.poll() is not None:
            print(f"  {service} EXITED with code {proc.returncode}")
            print(f"  --- tail of {log_path.name} ---")
            tail = log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-15:]
            for line in tail:
                print(f"  {line}")
            return 1
        if service == "web" and port_open(WEB_PORT):
            break
    if service == "bot":
        time.sleep(3)
        if proc.poll() is not None:
            print(f"  {service} died during startup, see {log_path}")
            return 1
    print(f"  {service} up (pid {proc.pid}) -> {log_path.relative_to(BASE)}")
    return 0


def status() -> int:
    print(f"  mariadb    port {DB_PORT:<5} {'UP' if port_open(DB_PORT) else 'down'}")
    print(f"  admin_web  port {WEB_PORT:<5} {'UP' if port_open(WEB_PORT) else 'down'}")
    for name in ("bot", "web"):
        procs = find(name)
        label = "UP" if procs else "down"
        pids = ",".join(str(p.pid) for p in procs)
        print(f"  {name:<10} {label:<5} {('pid ' + pids) if pids else ''}")
    return 0


def stop(all_: bool) -> int:
    for name in ("bot", "web"):
        procs = find(name)
        if not procs:
            print(f"  {name} not running")
        for proc in procs:
            print(f"  stopping {name} (pid {proc.pid})")
            try:
                proc.terminate()
            except Exception as exc:  # noqa: BLE001
                print(f"    terminate failed: {exc}")
    time.sleep(1.5)
    for name in ("bot", "web"):
        for proc in find(name):
            print(f"  killing {name} (pid {proc.pid})")
            try:
                proc.kill()
            except Exception:  # noqa: BLE001
                pass
    if all_:
        import psutil

        for proc in psutil.process_iter(["pid", "name"]):
            if (proc.info.get("name") or "").lower().startswith(("mariadbd", "mysqld")):
                print(f"  stopping MariaDB (pid {proc.info['pid']})")
                try:
                    proc.terminate()
                except Exception:  # noqa: BLE001
                    pass
    else:
        print("  MariaDB left running (use stop --all)")
    return 0


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "status":
        return status()
    if cmd == "stop":
        return stop("--all" in sys.argv)
    if cmd == "all":
        rc = start("web")
        return start("bot") or rc
    if cmd in SERVICES:
        return start(cmd)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
