"""登录后台，打开「材料生成器」，实跑一次生成并截图。

用法：python tools/shot_generator.py [school_value] [outfile]
默认 school_value=school:iit（学生证+课表），也会自动截一张日本线的。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

BASE_URL = "http://127.0.0.1:8899"


def env(key: str, default: str = "") -> str:
    p = BASE / ".env"
    if not p.exists():
        return default
    for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.startswith(key + "="):
            return line.split("=", 1)[1].strip()
    return default


def main() -> int:
    from playwright.sync_api import sync_playwright

    school = sys.argv[1] if len(sys.argv) > 1 else "iit"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else \
        BASE / "one-verify-tool" / "test_output" / "final" / "_admin_generator.png"
    out.parent.mkdir(parents=True, exist_ok=True)

    pw = env("ADMIN_WEB_PASSWORD")
    if not pw:
        print("!! .env 里没有 ADMIN_WEB_PASSWORD")
        return 1

    with sync_playwright() as p:
        br = p.chromium.launch(headless=True)
        pg = br.new_page(viewport={"width": 1360, "height": 1000})
        pg.goto(f"{BASE_URL}/login", wait_until="networkidle")
        pg.fill('input[name="password"]', pw)
        pg.click('button[type="submit"]')
        pg.wait_for_load_state("networkidle")
        print("login ->", pg.url)

        pg.goto(f"{BASE_URL}/generator", wait_until="networkidle")
        print("generator ->", pg.title())
        pg.select_option("#school", school)
        pg.fill("#first", "Yuxuan")
        pg.fill("#last", "Li")
        pg.fill("#seed_text", "SHOT-DEMO-1")
        # 只勾学生证 + 课表（iit 美国线）
        for box in pg.query_selector_all('input[name="docs"]'):
            want = box.get_attribute("value") in ("student_id_card", "class_schedule")
            if box.is_checked() != want:
                box.click()
        pg.click('button.small-btn')
        pg.wait_for_load_state("networkidle")
        pg.wait_for_timeout(1200)
        print("after generate ->", pg.url)
        pg.screenshot(path=str(out), full_page=True)
        print("shot ->", out, out.stat().st_size, "bytes")

        # 日本线再来一张
        pg.goto(f"{BASE_URL}/generator", wait_until="networkidle")
        pg.select_option("#school", "立命館大学")
        pg.wait_for_timeout(300)
        pg.fill("#seed_text", "SHOT-JP-1")
        for box in pg.query_selector_all('input[name="docs"]'):
            if not box.is_checked():
                box.click()
        pg.click('button.small-btn')
        pg.wait_for_load_state("networkidle")
        pg.wait_for_timeout(1500)
        jp = out.with_name("_admin_generator_jp.png")
        pg.screenshot(path=str(jp), full_page=True)
        print("shot ->", jp, jp.stat().st_size, "bytes")
        br.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
