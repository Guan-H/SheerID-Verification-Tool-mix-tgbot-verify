"""用真浏览器验证「选学校不自动生成、必须点生成才执行」。

要点：
1. 打开 /generator，登录。
2. 把学校的 <select> 改成日本校（触发 change），等 1.5s：
   - URL 必须还是 /generator（没有 302 到 ?job=...）
   - 勾选区必须换成 JP 三份（含 student_id_card）
3. 确认此时一个生成任务都没启动（没有 ?job= 参数、按钮文字仍是「生成」）。
4. 点「生成」，等任务结束，确认产物包含 student_id_card.png。
"""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

from playwright.sync_api import sync_playwright  # noqa: E402

BASE_URL = "http://127.0.0.1:8899"


def env(key: str) -> str:
    for line in (BASE / ".env").read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.startswith(key + "="):
            return line.split("=", 1)[1].strip()
    return ""


def main() -> int:
    fails: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        posts: list[str] = []
        page.on("request", lambda r: posts.append(r.url) if r.method == "POST" else None)

        page.goto(f"{BASE_URL}/login")
        page.fill('input[name="password"]', env("ADMIN_WEB_PASSWORD"))
        page.click('button[type="submit"], input[type="submit"]')
        page.wait_for_load_state()

        page.goto(f"{BASE_URL}/generator")
        posts.clear()

        # 选一个日本校（东京大学）：先按 option 文本找到 value，再按 value 选中
        opts = page.eval_on_selector_all(
            "#school option", "els => els.map(e => [e.value, e.textContent.trim()])")
        jp_val = next((v for v, t in opts if "東京大学" in t or "京都大学" in t), None)
        print("option count   :", len(opts), "jp pick:", jp_val)
        if not jp_val:
            fails.append("学校下拉里找不到日本校")
            browser.close()
            print("[FAIL]", fails)
            return 1
        page.select_option("#school", value=jp_val)
        page.wait_for_timeout(1500)

        print("URL after select :", page.url)
        print("POSTs after select:", posts)
        if "job=" in page.url:
            fails.append("选学校就提交了表单（URL 带 job=）")
        if any("/generator" in u for u in posts):
            fails.append(f"选学校触发了 POST: {posts}")

        labels = page.eval_on_selector_all(
            '#gen-docs label', "els => els.map(e => e.textContent.trim())")
        print("doc checkboxes  :", labels)
        if not any("学生証" in x for x in labels):
            fails.append("JP 文档清单里没有 学生証")
        if not any("成績" in x or "成绩" in x for x in labels):
            fails.append("JP 文档清单里没有成績証明書")
        if len(labels) != 4:
            fails.append(f"JP 应 4 份，实际 {len(labels)} 份")

        checked = page.eval_on_selector_all(
            '#gen-docs input:checked', "els => els.map(e => e.value)")
        print("checked by default:", checked)

        btn = page.inner_text("#gen-submit")
        print("button text     :", btn)
        if "提交中" in btn:
            fails.append("还没点按钮就进入提交中状态")

        # 真正点一次生成
        page.click("#gen-submit")
        page.wait_for_timeout(500)
        print("button after click:", page.inner_text("#gen-submit"))
        for _ in range(120):
            if "job=" in page.url:
                break
            page.wait_for_timeout(500)
        print("URL after click :", page.url)
        if "job=" not in page.url:
            fails.append("点了生成却没有启动任务")

        # 等任务真的跑完（页面初次返回时还在排队）
        job = re.search(r"[?&]job=([0-9a-f]+)", page.url).group(1)
        state = {}
        for _ in range(240):
            state = page.evaluate(
                "async (j) => (await fetch('/generator/job/' + j)).json()", job)
            if state.get("state") in ("done", "error"):
                break
            page.wait_for_timeout(500)
        print("job state       :", state.get("state"), "elapsed", state.get("elapsed"),
              "errors", state.get("errors"))
        if state.get("state") != "done":
            fails.append(f"任务没有成功: {state.get('state')} {state.get('errors')}")
        page.goto(f"{BASE_URL}/generator?job={job}")
        page.wait_for_timeout(800)

        html = page.content()
        run = re.search(r"generated/packs/([0-9-]+-[0-9a-f]+)", html)
        if not run:
            fails.append("页面里找不到产物目录")
        else:
            pack = BASE / "admin_web" / "static" / "generated" / "packs" / run.group(1)
            files = sorted(f.name for f in pack.iterdir() if f.suffix in (".png", ".pdf"))
            print("pack            :", pack.name)
            print("files           :", files)
            if "student_id_card.png" not in files:
                fails.append("产物里没有 student_id_card.png")

        # ---- 印度线：切到 IN 校，勾选项要换成 Bonafide/Grade Card/Fee Receipt 四件，
        # 且同样不能触发 POST（选校只换清单，点「生成」才跑）。
        posts.clear()
        page.goto(f"{BASE_URL}/generator")
        opts = page.eval_on_selector_all(
            "#school option", "els => els.map(e => [e.value, e.textContent.trim()])")
        in_val = next((v for v, t in opts if "Indian Institute of Technology" in t), None)
        print("IN pick         :", in_val)
        if not in_val:
            fails.append("学校下拉里找不到印度校")
        else:
            page.select_option("#school", value=in_val)
            page.wait_for_timeout(1200)
            in_labels = page.eval_on_selector_all(
                '#gen-docs label', "els => els.map(e => e.textContent.trim())")
            print("IN checkboxes   :", in_labels)
            print("IN URL after select:", page.url, "POSTs:", posts)
            if "job=" in page.url or any("/generator" in u for u in posts):
                fails.append("选印度校就提交了表单")
            if len(in_labels) != 4:
                fails.append(f"IN 应 4 份，实际 {len(in_labels)} 份")
            if not any("Bonafide" in x or "在读" in x for x in in_labels):
                fails.append("IN 勾选项里没有 Bonafide 在读证明")
            if not any("Fee Receipt" in x or "缴费" in x for x in in_labels):
                fails.append("IN 勾选项里没有 Fee Receipt")
        browser.close()

    print()
    if fails:
        print("[FAIL]")
        for x in fails:
            print("  -", x)
        return 1
    print("[PASS] 选学校不触发生成；勾选项随线路切换（JP 4 份 / IN 4 份）；点「生成」才跑，JP 齐全")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
