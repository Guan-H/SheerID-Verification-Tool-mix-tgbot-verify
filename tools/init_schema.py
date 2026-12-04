"""Initialise the project database schema by instantiating the app's Database class."""
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

from database_mysql import Database  # noqa: E402

db = Database()
print("Database() constructed ->", type(db).__name__)

try:
    import pymysql
    from dotenv import load_dotenv
    import os
    load_dotenv(BASE / ".env")
    conn = pymysql.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3307")),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DATABASE"),
        charset="utf8mb4",
    )
    with conn.cursor() as cur:
        cur.execute("SHOW TABLES")
        rows = [r[0] for r in cur.fetchall()]
        print(f"tables in {os.getenv('MYSQL_DATABASE')}: {len(rows)} -> {rows}")
        for table in rows:
            cur.execute(f"SELECT COUNT(*) FROM `{table}`")
            print(f"  {table:<28} {cur.fetchone()[0]:>6} rows")
    conn.close()
except Exception as exc:  # noqa: BLE001
    print(f"schema inspection failed: {type(exc).__name__}: {exc}")
