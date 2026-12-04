"""截两张图证明「点生成后有反应」：
1. 运行中：进度条 + 当前步骤 + 已用秒数 + 滚动日志；
2. 完成：结果卡片。
"""
from __future__ import annotations

import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

BASE_URL = "http://127.0.0.1:8899"
OUT = BASE / "one-verify-tool" / "test_output" / "final"


def env(key: str) -> str:
    p = BASE / ".env"
    if not p.exists():
        return ""
    for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.startswith(key + "="):
            return line.split("=", 1)[1].strip()
    return ""


def main() -> int:
    from playwright.sync_api import sync_playwright

    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        br = p.chromium.launch(headless=True)
        pg = br.new_page(viewport={"width": 1360, "height": 1000})
        pg.goto(f"{BASE_URL}/login", wait_until="networkidle")
        pg.fill('input[name="password"]', env("ADMIN_WEB_PASSWORD"))
        pg.click('button[type="submit"]')
        pg.wait_for_load_state("networkidle")

        pg.goto(f"{BASE_URL}/generator", wait_until="networkidle")
        pg.select_option("#school", "iit")
        pg.fill("#seed_text", "PROGRESS-DEMO")
        for box in pg.query_selector_all('input[name="docs"]'):
            if not box.is_checked():
                box.click()          # 4 份全勾，跑得久一点，好抓运行中状态
        pg.click("#gen-submit")

        # 一出现进度面板就截图
        pg.wait_for_selector("#gen-progress", timeout=30000)
        run_url = pg.url
        print("running ->", run_url)
        for i in range(14):
            pg.wait_for_timeout(700)
            txt = pg.inner_text("#gen-pct") + "% | " + pg.inner_text("#gen-cur") + \
                  " | " + pg.inner_text("#gen-ela") + "s"
            print(f"  poll#{i+1}: {txt}")
            if "正在生成" in pg.inner_text("body") or i < 3:
                pass
        shot = OUT / "_admin_generator_running.png"
        pg.screenshot(path=str(shot), full_page=True)
        print("shot ->", shot, shot.stat().st_size, "bytes")

        # 等完成
        for _ in range(90):
            body = pg.inner_text("body")
            if "生成结果" in body or "生成失败" in body:
                break
            pg.wait_for_timeout(500)
        done = OUT / "_admin_generator_done.png"
        pg.screenshot(path=str(done), full_page=True)
        print("shot ->", done, done.stat().st_size, "bytes")
        print("cards ->", len(pg.query_selector_all(".gen-card")))
        br.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
