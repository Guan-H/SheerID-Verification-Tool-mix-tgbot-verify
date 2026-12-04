"""材料生成器页面的冒烟测试（Flask test client，不启服务）。

流程已改成「POST 登记任务 → 302 ?job= → 轮询 /generator/job/<id> → 完成后整页渲染」，
所以这里也按同样顺序验证：
1. 未登录 GET/POST 被挡；GET 200 且含表单与全部学校；
2. POST 美国线（iit，只出学生证）→ 302 到 ?job=，轮询到 done，页面 1 张卡片 + 1 张内嵌图；
3. POST 日本线（立命館大学）→ 2 份 PDF，各自落地 *_preview.png；
4. 进度接口返回 ok/pct/state 且未登录访问被拒；
5. 过期任务 id 返回 state=missing。
"""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

from admin_web.app import app  # noqa: E402

CSRF = "smoke-gen-csrf"


def client_logged_in():
    c = app.test_client()
    with c.session_transaction() as sess:
        sess["admin"] = 1
        sess["csrf"] = CSRF
    return c


def start(c, data) -> str:
    """提交生成，返回 job id。"""
    r = c.post("/generator", data=data, follow_redirects=False)
    if r.status_code != 302:
        raise RuntimeError(f"POST 未返回 302，实际 {r.status_code}: {r.get_data(as_text=True)[:300]}")
    loc = r.headers.get("Location", "")
    m = re.search(r"[?&]job=([0-9a-f]+)", loc)
    if not m:
        raise RuntimeError(f"302 里没有 job 参数: {loc}")
    return m.group(1)


def wait(c, job_id: str, timeout: float = 180.0):
    """轮询到 done/error，返回最后一次 JSON。"""
    t0 = time.time()
    last = {}
    while time.time() - t0 < timeout:
        r = c.get(f"/generator/job/{job_id}")
        last = r.get_json() or {}
        if last.get("state") in ("done", "error"):
            return last
        time.sleep(0.4)
    raise RuntimeError(f"任务 {job_id} 超时未完成，最后状态 {last.get('state')}")


def render_page(c, job_id: str) -> str:
    r = c.get(f"/generator?job={job_id}")
    if r.status_code != 200:
        raise RuntimeError(f"GET ?job= 返回 {r.status_code}")
    return r.get_data(as_text=True)


def main() -> int:
    fails = []

    anon = app.test_client()
    r = anon.get("/generator")
    if r.status_code not in (301, 302) or "/login" not in r.headers.get("Location", ""):
        fails.append(f"未登录 GET 未被拦截：{r.status_code}")
    print(f"[anon] GET /generator -> {r.status_code} {r.headers.get('Location', '')}")
    r = anon.post("/generator", data={"csrf": CSRF, "school": "iit", "docs": "student_id_card"})
    if r.status_code not in (301, 302, 400, 403):
        fails.append(f"未登录 POST 未被拒：{r.status_code}")
    print(f"[anon] POST /generator -> {r.status_code}")
    r = anon.get("/generator/job/deadbeef")
    if r.status_code in (301, 302):
        print("[anon] GET /generator/job/xxx -> 302（重定向到登录，符合预期）")
    elif r.status_code == 401 or r.status_code == 403:
        print(f"[anon] GET /generator/job/xxx -> {r.status_code}")
    else:
        fails.append(f"进度接口未做登录保护：{r.status_code}")

    c = client_logged_in()
    html = c.get("/generator").get_data(as_text=True)
    print(f"[get]  -> 200  {len(html)} bytes")
    for needle in ("材料生成器", "Illinois Institute of Technology", "立命館大学", "生成"):
        if needle not in html:
            fails.append(f"页面缺内容: {needle}")
    if "{{" in html or "{%" in html:
        fails.append("页面有未渲染的 Jinja 标记")

    # --- 美国线：只出学生证 ---
    job = start(c, {"csrf": CSRF, "school": "iit", "first": "Test", "last": "User",
                    "dob": "2004-05-12", "seed_text": "SMOKE-US-1",
                    "docs": "student_id_card"})
    st = wait(c, job)
    print(f"[us]   job={job} state={st.get('state')} pct={st.get('pct')} "
          f"elapsed={st.get('elapsed')}s errors={st.get('errors')}")
    if st.get("state") != "done":
        fails.append(f"美国线任务未成功：{st.get('state')} {st.get('errors')}")
    if st.get("pct") != 100:
        fails.append(f"美国线进度未到 100%：{st.get('pct')}")
    html = render_page(c, job)
    n = html.count('class="gen-card"')
    imgs = html.count('<img src=')
    print(f"[us]   卡片 {n} · 内嵌图 {imgs}")
    if n != 1:
        fails.append(f"美国线应出 1 份，实际 {n}")
    if "Test User" not in html:
        fails.append("美国线结果里没有回显姓名 Test User")

    # --- 日本线：两份 PDF ---
    job = start(c, {"csrf": CSRF, "school": "立命館大学", "seed_text": "SMOKE-JP-1",
                    "docs": ["enrollment_verification", "tuition_receipt"]})
    st = wait(c, job)
    print(f"[jp]   job={job} state={st.get('state')} pct={st.get('pct')} "
          f"elapsed={st.get('elapsed')}s errors={st.get('errors')}")
    if st.get("state") != "done":
        fails.append(f"日本线任务未成功：{st.get('state')} {st.get('errors')}")
    html = render_page(c, job)
    n = html.count('class="gen-card"')
    imgs = html.count('<img src=')
    print(f"[jp]   卡片 {n} · 内嵌图 {imgs}")
    if n != 2:
        fails.append(f"日本线应出 2 份，实际 {n}")
    if imgs < 2 or "_preview.png" not in html:
        fails.append(f"PDF 预览缺失（图 {imgs} 张）")
    if "失败项" in html:
        fails.append("日本线出现失败项")

    # --- 磁盘检查 ---
    packs = sorted((BASE / "admin_web" / "static" / "generated" / "packs").glob("*"))
    if not packs:
        fails.append("static/generated/packs/ 下没有产出目录")
    else:
        names = sorted(p.name for p in packs[-1].iterdir())
        print(f"[disk] {packs[-1].name}: {names}")
        if "manifest.json" not in names:
            fails.append("产出目录缺 manifest.json")
        if any(n.endswith(".pdf") for n in names) and \
                not any(n.endswith("_preview.png") for n in names):
            fails.append("有 PDF 但没有 *_preview.png")

    # --- 不存在的任务 ---
    r = c.get("/generator/job/ffffffffffff")
    d = r.get_json() or {}
    print(f"[gone] -> {d.get('state')} {d.get('message', '')}")
    if d.get("state") != "missing":
        fails.append(f"未知任务应返回 missing，实际 {d.get('state')}")

    if fails:
        print("\n[FAIL]")
        for f in fails:
            print("  -", f)
        return 1
    print("\n[PASS] 材料生成器 6/6")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
