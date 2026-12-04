"""把 Camoufox 提交环境的值全部打印出来，用来核对「是不是 US 环境」。

核对项：navigator.language / languages / timezone / UA / platform / 屏幕 /
出口 IP（浏览器自己看到的）/ 页面语言。

用法：
    python tools/probe_env.py
    python tools/probe_env.py --vid 6b0e90b644c1951d3faf54e3
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PROGRAM_ID = "67c8c14f5f17a83b745e3f82"

JS_ENV = """() => ({
  language: navigator.language,
  languages: navigator.languages,
  timezone: (window.Intl && Intl.DateTimeFormat)
    ? Intl.DateTimeFormat().resolvedOptions().timeZone : null,
  tzOffsetMin: new Date().getTimezoneOffset(),
  platform: navigator.platform,
  ua: navigator.userAgent,
  screen: [screen.width, screen.height, screen.colorDepth],
  window: [window.innerWidth, window.innerHeight],
  dpr: window.devicePixelRatio,
  hardware: navigator.hardwareConcurrency,
  touch: navigator.maxTouchPoints,
  acceptLangHint: (document.documentElement.getAttribute('lang') || ''),
})"""

JS_IP = """async () => {
  try {
    const r = await fetch('https://ipinfo.io/json', { cache: 'no-store' });
    return await r.json();
  } catch (e) { return { error: String(e) }; }
}"""


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vid", default="6b0e90b644c1951d3faf54e3")
    ap.add_argument("--headless", action="store_true")
    a = ap.parse_args()

    for ln in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if ln and not ln.startswith("#") and "=" in ln:
            k, v = ln.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

    from camoufox.async_api import AsyncCamoufox
    from onestudent.browser_flow import _camoufox_kwargs

    kw = _camoufox_kwargs(headless=a.headless)
    print("camoufox kwargs:", json.dumps(kw, ensure_ascii=False, default=str), "\n")

    url = f"https://services.sheerid.com/verify/{PROGRAM_ID}/?verificationId={a.vid}"
    async with AsyncCamoufox(**kw) as browser:
        page = await browser.new_page()
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_timeout(4000)
        env = await page.evaluate(JS_ENV)
        ip = await page.evaluate(JS_IP)
        text = (await page.evaluate("document.body.innerText") or "")[:400]
    print("--- 浏览器环境 ---")
    for k, v in env.items():
        print(f"  {k:16} = {v}")
    print("\n--- 浏览器视角的出口 ---")
    for k in ("ip", "country", "region", "city", "org", "timezone", "error"):
        if k in (ip or {}):
            print(f"  {k:16} = {ip[k]}")
    print("\n--- 页面文案（前 400 字）---")
    print("  " + text.replace("\n", " / ")[:400])
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
