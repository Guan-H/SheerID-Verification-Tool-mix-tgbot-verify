"""印度线端到端自检：登录 → /generator 选印度校 → 等任务 → 四份产物 → ZIP。

用法：python tools/_check_in_flow.py ["学校名"]
不带参数时取 /generator 下拉里第一个印度校。
"""
from __future__ import annotations

import io
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request
import zipfile
import http.cookiejar

BASE = "http://127.0.0.1:8899"
ROOT = pathlib.Path(__file__).resolve().parent.parent


def _password() -> str:
    env = {}
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"')
    return env["ADMIN_WEB_PASSWORD"]


def main() -> int:
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    r = op.open(BASE + "/login", urllib.parse.urlencode({"password": _password()}).encode())
    print(f"login            : {r.status} -> {r.url}")

    html = op.open(BASE + "/generator").read().decode("utf-8")
    schools = re.findall(r'<option value="([^"]+)"', html)
    want = sys.argv[1] if len(sys.argv) > 1 else ""
    if want:
        school = want
    else:
        school = next(s for s in schools
                      if s.startswith(("Indian Institute of Technology", "University of Delhi",
                                       "Banaras Hindu", "Anna University", "Manipal")))
    print(f"schools          : {len(schools)} (选: {school})")
    if school not in schools:
        print(f"[FAIL] 下拉里没有 {school}")
        return 1

    csrf = re.search(r'name="csrf" value="([^"]+)"', html)
    payload = {
        "school": school, "first": "Aarav", "last": "Sharma",
        "dob": "2004-06-11", "seed_text": "",
    }
    if csrf:
        payload["csrf"] = csrf.group(1)
    t0 = time.time()
    r = op.open(BASE + "/generator", urllib.parse.urlencode(payload).encode())
    job = urllib.parse.parse_qs(urllib.parse.urlparse(r.url).query).get("job", [""])[0]
    print(f"job              : {job}  (POST {(time.time() - t0) * 1000:.0f}ms)")

    page = ""
    for _ in range(180):
        page = op.open(BASE + f"/generator?job={job}").read().decode("utf-8")
        if "打包下载 ZIP" in page or "生成失败" in page:
            break
        time.sleep(1)
    files = sorted(set(re.findall(r">([^<>]+\.(?:png|pdf))<", page)))
    print(f"files            : {files}")
    errors = re.findall(r'class="gen-err">([^<]+)<', page)
    if errors:
        print(f"errors           : {errors}")

    m = re.search(r'/generator/zip/([0-9A-Za-z\-]+)', page)
    if not m:
        print("[FAIL] 页面没有 ZIP 链接")
        return 1
    z = op.open(BASE + "/generator/zip/" + m.group(1))
    data = z.read()
    zf = zipfile.ZipFile(io.BytesIO(data))
    entries = [(n, zf.getinfo(n).file_size) for n in zf.namelist()]
    print(f"zip              : {z.status} {z.headers.get('Content-Type')} {len(data) / 1024:.0f}KB "
          f"crc={zf.testzip()}")
    for n, size in entries:
        print(f"  - {n:34} {size / 1024:8.1f}KB")

    need = {"student_id_card.png", "enrollment_verification.pdf",
            "academic_transcript.pdf", "tuition_receipt.pdf"}
    got = {n.rsplit("/", 1)[-1] for n, _ in entries}
    missing = need - got
    ok = not missing and len(files) == 4
    print(f"[{'PASS' if ok else 'FAIL'}] 缺: {sorted(missing) if missing else '无'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
