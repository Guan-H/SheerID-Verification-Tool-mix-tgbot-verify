"""国家分类（学校下拉 optgroup + 顶部国家按钮）的真浏览器自检。

验四件事：
1. 下拉里有 3 个 optgroup（美国/日本/印度），选项总数与页面一致；
2. 顶部 4 个 pill（全部/美国/日本/印度）计数正确；
3. 点「印度」只筛列表、不提交（URL 无 job=、无 POST），下拉只剩印度校；
4. 筛完自动选中的第一所印度校会把「要生成哪些」换成印度 4 件。
"""
from __future__ import annotations

import sys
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

        pills = page.eval_on_selector_all(
            "#gen-country .pill", "els => els.map(e => e.textContent.replace(/\\s+/g,' ').trim())")
        print("pills          :", pills)
        if len(pills) != 4:
            fails.append(f"应有 4 个国家按钮，实际 {len(pills)}")

        groups = page.eval_on_selector_all(
            "#school optgroup", "els => els.map(e => [e.label, e.getAttribute('data-kind'), e.children.length])")
        print("optgroups      :", groups)
        if len(groups) != 3:
            fails.append(f"应有 3 个 optgroup，实际 {len(groups)}")
        total = sum(g[2] for g in groups)
        if total != 46:
            fails.append(f"选项总数应为 46（45 美 + 16 日 + 20 印 去重后实际由服务端决定），实际 {total}")

        # 点「印度」
        page.click('#gen-country .pill[data-kind="in"]')
        page.wait_for_timeout(400)
        print("URL after click:", page.url, "POSTs:", posts)
        if "job=" in page.url:
            fails.append("点国家按钮触发了提交")
        if any("/generator" in u for u in posts):
            fails.append(f"点国家按钮触发了 POST: {posts}")

        visible = page.eval_on_selector_all(
            "#school option", "els => els.filter(o => !o.hidden).map(o => o.value)")
        print("visible opts   :", len(visible), visible[:2])
        if not visible or not all("Indian" in v or "University" in v or "Institute" in v
                                 or "Amity" in v or "Manipal" in v or "Vellore" in v
                                 or "SRM" in v or "Osmania" in v or "Jadavpur" in v
                                 or "Anna" in v or "Savitribai" in v or "Banaras" in v
                                 or "Birla" in v for v in visible):
            fails.append("筛选后仍有非印度校")
        if len(visible) != 20:
            fails.append(f"印度校应为 20 所，实际 {len(visible)}")

        labels = page.eval_on_selector_all(
            '#gen-docs label', "els => els.map(e => e.textContent.trim())")
        print("docs after in  :", labels)
        if len(labels) != 4 or not any("Bonafide" in x for x in labels):
            fails.append("筛到印度校后文档清单没换成印度 4 件")

        # 回到「全部」，所有选项应恢复可见
        page.click('#gen-country .pill[data-kind="all"]')
        page.wait_for_timeout(300)
        shown = page.eval_on_selector_all(
            "#school option", "els => els.filter(o => !o.hidden).length")
        print("visible after all:", shown)
        if shown != total:
            fails.append(f"点「全部」后应恢复 {total} 个选项，实际 {shown}")

        browser.close()

    print()
    if fails:
        print("[FAIL]")
        for f in fails:
            print("  -", f)
        return 1
    print("[PASS] 学校下拉按国家分组；国家按钮只筛列表不提交；筛到印度校自动换成印度 4 件")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
