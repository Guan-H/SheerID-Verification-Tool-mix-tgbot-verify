"""探测某条出口能不能过 Cloudflare Turnstile。

只加载 SheerID 表单页并读取文案，不提交、不消耗验证单。
判据：页面出现「无法确认您是真人 / couldn't verify you're human」即失败。

用法：
    python tools/probe_turnstile.py --proxy direct
    python tools/probe_turnstile.py --proxy socks5://127.0.0.1:3067
    python tools/probe_turnstile.py --proxy socks5://127.0.0.1:7897
"""
from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PROGRAM_ID = "67c8c14f5f17a83b745e3f82"
FAIL_WORDS = ("无法确认您是真人", "couldn't verify you're human",
              "could not verify you're human", "验证失败", "请重试")
OK_WORDS = ("验证我的学生身份", "verify my student", "国家", "country")


async def run(proxy: str, vid: str, wait: int) -> int:
    from camoufox.async_api import AsyncCamoufox
    from onestudent.browser_flow import _camoufox_kwargs

    kwargs = _camoufox_kwargs(headless=True)
    if proxy and proxy != "direct":
        kwargs["proxy"] = {"server": proxy}
    else:
        # 彻底绕开系统代理，直连本机出口
        kwargs["proxy"] = None
        kwargs.setdefault("args", [])
        kwargs["args"] = list(kwargs["args"]) + ["--proxy-server=direct://",
                                                 "--proxy-bypass-list=*"]

    url = f"https://services.sheerid.com/verify/{PROGRAM_ID}/?verificationId={vid}"
    async with AsyncCamoufox(**kwargs) as browser:
        page = await browser.new_page()
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_timeout(wait * 1000)
        text = await page.evaluate("document.body.innerText")
    low = (text or "").lower()
    failed = any(w.lower() in low for w in FAIL_WORDS)
    ok = any(w.lower() in low for w in OK_WORDS)
    print(f"proxy={proxy}")
    print(f"  form_rendered = {ok}   turnstile_failed = {failed}   chars = {len(text or '')}")
    if failed:
        for w in FAIL_WORDS:
            if w.lower() in low:
                print(f"  命中失败文案: {w}")
    return 0 if (ok and not failed) else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--proxy", default="direct",
                    help="direct / socks5://127.0.0.1:PORT / http://host:port")
    ap.add_argument("--vid", default="6b0e3795651b82612928bb46")
    ap.add_argument("--wait", type=int, default=25)
    a = ap.parse_args()
    if a.proxy == "direct":
        os.environ.pop("SHEERID_PROXY", None)
    else:
        os.environ["SHEERID_PROXY"] = a.proxy
    return asyncio.run(run(a.proxy, a.vid, a.wait))


if __name__ == "__main__":
    sys.exit(main())
