"""Bootstrap a self-contained MariaDB instance for this project (no admin rights needed).

Downloads the official MariaDB winx64 ZIP into .localdb/, initialises a data
directory, starts the server on the port from .env (MYSQL_PORT), then creates the
database and the application user defined in .env.

Usage:
    python tools/bootstrap_localdb.py            # download/init/start/seed
    python tools/bootstrap_localdb.py --status   # report only
"""
from __future__ import annotations

import argparse
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
LOCALDB = BASE / ".localdb"
VERSION = "11.4.2"
ZIP_NAME = f"mariadb-{VERSION}-winx64.zip"
URLS = [
    f"https://archive.mariadb.org/mariadb-{VERSION}/winx64-packages/{ZIP_NAME}",
    f"https://downloads.mariadb.com/MariaDB/mariadb-{VERSION}/winx64-packages/{ZIP_NAME}",
]
ROOT_PW = "localdb-root-pw"

sys.path.insert(0, str(BASE))
try:
    from dotenv import load_dotenv

    load_dotenv(BASE / ".env")
except Exception:  # noqa: BLE001
    pass

DB_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("MYSQL_PORT", "3307"))
DB_USER = os.getenv("MYSQL_USER", "tgbot_user")
DB_PASS = os.getenv("MYSQL_PASSWORD", "localdb-app-pw")
DB_NAME = os.getenv("MYSQL_DATABASE", "tgbot_verify")


def log(msg: str) -> None:
    print(msg, flush=True)


def port_open(host: str, port: int, timeout: float = 1.0) -> bool:
    s = socket.socket()
    s.settimeout(timeout)
    try:
        s.connect((host, port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def find_root() -> Path | None:
    """Locate the extracted mariadb-*-winx64 directory."""
    if not LOCALDB.is_dir():
        return None
    for child in sorted(LOCALDB.iterdir()):
        if child.is_dir() and (child / "bin" / "mariadbd.exe").is_file():
            return child
    return None


def download() -> Path:
    target = LOCALDB / ZIP_NAME
    LOCALDB.mkdir(parents=True, exist_ok=True)
    if target.is_file() and target.stat().st_size > 80 * 1024 * 1024:
        log(f"[1/5] zip already present: {target.name} ({target.stat().st_size/1024/1024:.1f} MB)")
        return target
    last_err = None
    for url in URLS:
        try:
            log(f"[1/5] downloading {url}")
            req = urllib.request.Request(url, headers={"User-Agent": "localdb-bootstrap/1.0"})
            with urllib.request.urlopen(req, timeout=60) as resp, open(target, "wb") as fh:
                total = int(resp.headers.get("Content-Length") or 0)
                got = 0
                while True:
                    chunk = resp.read(1024 * 512)
                    if not chunk:
                        break
                    fh.write(chunk)
                    got += len(chunk)
                    if total and got % (1024 * 1024 * 10) < 1024 * 512:
                        log(f"      {got/1024/1024:6.1f} / {total/1024/1024:.1f} MB")
            log(f"      saved {target.stat().st_size/1024/1024:.1f} MB")
            return target
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            log(f"      failed: {type(exc).__name__}: {exc}")
    raise SystemExit(f"download failed: {last_err}")


def extract(archive: Path) -> Path:
    root = find_root()
    if root:
        log(f"[2/5] already extracted: {root.name}")
        return root
    log(f"[2/5] extracting {archive.name}")
    with zipfile.ZipFile(archive) as zf:
        zf.extractall(LOCALDB)
    root = find_root()
    if not root:
        raise SystemExit("extract failed: mariadbd.exe not found")
    log(f"      -> {root.name}")
    return root


def init_datadir(root: Path) -> None:
    datadir = LOCALDB / "data"
    installer = root / "bin" / "mariadb-install-db.exe"
    if not installer.is_file():
        installer = root / "bin" / "mysql_install_db.exe"
    if (datadir / "mysql").is_dir():
        log("[3/5] datadir already initialised")
        return
    log("[3/5] initialising datadir")
    cmd = [
        str(installer),
        f"--datadir={datadir}",
        f"--password={ROOT_PW}",
        "--port", str(DB_PORT),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if res.returncode != 0:
        log(res.stdout[-3000:])
        log(res.stderr[-3000:])
        raise SystemExit(f"mariadb-install-db failed: {res.returncode}")
    log("      ok")


def start_server(root: Path) -> subprocess.Popen:
    datadir = LOCALDB / "data"
    if port_open(DB_HOST, DB_PORT):
        log(f"[4/5] server already listening on {DB_HOST}:{DB_PORT}")
        return None  # type: ignore[return-value]
    log(f"[4/5] starting mariadbd on {DB_HOST}:{DB_PORT}")
    server = root / "bin" / "mariadbd.exe"
    if not server.is_file():
        server = root / "bin" / "mysqld.exe"
    logfile = open(LOCALDB / "server.log", "ab")
    proc = subprocess.Popen(
        [
            str(server),
            f"--datadir={datadir}",
            f"--port={DB_PORT}",
            f"--bind-address={DB_HOST}",
            "--skip-name-resolve",
            "--character-set-server=utf8mb4",
            "--collation-server=utf8mb4_unicode_ci",
            "--console",
        ],
        stdout=logfile,
        stderr=subprocess.STDOUT,
    )
    for _ in range(120):
        if port_open(DB_HOST, DB_PORT):
            log(f"      up (pid {proc.pid})")
            return proc
        if proc.poll() is not None:
            tail = (LOCALDB / "server.log").read_text(errors="replace")[-2000:]
            raise SystemExit(f"mariadbd exited early:\n{tail}")
        time.sleep(0.5)
    raise SystemExit("mariadbd did not open the port within 60s")


def seed_database() -> None:
    import pymysql

    log("[5/5] creating database and application user")
    conn = pymysql.connect(host=DB_HOST, port=DB_PORT, user="root", password=ROOT_PW,
                           charset="utf8mb4", autocommit=True)
    with conn.cursor() as cur:
        cur.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cur.execute(f"CREATE USER IF NOT EXISTS %s@'%%' IDENTIFIED BY %s", (DB_USER, DB_PASS))
        cur.execute(f"CREATE USER IF NOT EXISTS %s@'localhost' IDENTIFIED BY %s", (DB_USER, DB_PASS))
        cur.execute(f"GRANT ALL PRIVILEGES ON `{DB_NAME}`.* TO %s@'%%'", (DB_USER,))
        cur.execute(f"GRANT ALL PRIVILEGES ON `{DB_NAME}`.* TO %s@'localhost'", (DB_USER,))
        cur.execute("FLUSH PRIVILEGES")
        cur.execute("SHOW DATABASES")
        dbs = [r[0] for r in cur.fetchall()]
    conn.close()
    log(f"      database={DB_NAME} user={DB_USER} databases={dbs}")


def status() -> int:
    root = find_root()
    log(f"localdb root: {root or 'absent'}")
    log(f"port {DB_HOST}:{DB_PORT} -> {'OPEN' if port_open(DB_HOST, DB_PORT) else 'closed'}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()
    if args.status:
        return status()
    log(f"target: {DB_HOST}:{DB_PORT} / db={DB_NAME} user={DB_USER}")
    archive = download()
    root = extract(archive)
    init_datadir(root)
    start_server(root)
    seed_database()
    log("done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
