"""走真实 HTTP：登录 → 提交生成 → 轮询任务，验证每所学校都能跑完（不再卡在"派生身份"）。

用法：
    python tools/check_generator_live.py [学校 key ...]
不给参数时逐个跑全部美国线学校（每校只生成学生证，最快）。
"""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import requests  # noqa: E402

BASE_URL = "http://127.0.0.1:8899"


def env(key: str) -> str:
    p = BASE / ".env"
    for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.startswith(key + "="):
            return line.split("=", 1)[1].strip()
    return ""


def login() -> requests.Session:
    s = requests.Session()
    r = s.get(f"{BASE_URL}/login")
    m = re.search(r'name="csrf" value="([^"]+)"', r.text)
    data = {"password": env("ADMIN_WEB_PASSWORD")}
    if m:
        data["csrf"] = m.group(1)
    s.post(f"{BASE_URL}/login", data=data, allow_redirects=True)
    return s


def run_school(s: requests.Session, school: str, docs=("student_id_card",)) -> tuple:
    # 表单里有隐藏的 csrf 字段，少了它 csrf_protect() 直接 400
    page = s.get(f"{BASE_URL}/generator").text
    m_csrf = re.search(r'name="csrf" value="([^"]+)"', page)
    data = {"school": school, "seed_text": f"LIVE-{school}", "docs": list(docs)}
    if m_csrf:
        data["csrf"] = m_csrf.group(1)
    r = s.post(f"{BASE_URL}/generator", data=data, allow_redirects=False)
    loc = r.headers.get("Location", "")
    m = re.search(r"[?&]job=([0-9a-f]+)", loc)
    if r.status_code != 302 or not m:
        return school, "POST-FAIL", f"{r.status_code} {loc}", []
    job = m.group(1)
    t0 = time.time()
    while time.time() - t0 < 300:
        d = s.get(f"{BASE_URL}/generator/job/{job}").json()
        if d.get("state") in ("done", "error"):
            cards = s.get(f"{BASE_URL}/generator?job={job}").text.count('class="gen-card"')
            return school, d["state"], f"{d['elapsed']}s cards={cards}", d["errors"]
        time.sleep(0.5)
    return school, "TIMEOUT", f">{300}s", []


def main() -> int:
    keys = sys.argv[1:]
    if not keys:
        from utils import university_registry as ureg
        keys = ureg.all_keys()
    s = login()
    fails = []
    for k in keys:
        school, state, info, errs = run_school(s, k)
        flag = "ok  " if state == "done" else "FAIL"
        print(f"[{flag}] {k:10} {state:9} {info} {errs if errs else ''}")
        if state != "done":
            fails.append(f"{k}: {state} {errs}")
    print()
    if fails:
        print("[FAIL]")
        for f in fails:
            print("  -", f)
        return 1
    print(f"[PASS] {len(keys)} 所学校全部跑完")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
