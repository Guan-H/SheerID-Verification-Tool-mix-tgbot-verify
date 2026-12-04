"""从 SheerID 认证页面获取 Cloudflare Turnstile 的 captchaToken。

SheerID 的「提交学生信息」步骤要求表单里带 captchaToken，该 token 只能由
页面里的 Cloudflare Turnstile 在真实浏览器中生成。这里用 Camoufox（Firefox）
打开真实验证页，等待 Turnstile 自动通过后取出 token，再把 token + 同一会话的
cookie / UA 交给 httpx 去提交。

Turnstile token 的读取方式（按可靠性排序）：
1. 隐藏输入框 `input[name="cf-chl-widget-<id>_response"]` 的 value
2. `window.turnstile.getResponse(widgetId)`
"""

from __future__ import annotations

import logging
import time
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


_READ_TOKEN_JS = r"""
() => {
  try {
    const hidden = document.querySelector('input[name^="cf-chl-widget-"][name$="_response"]');
    if (hidden && typeof hidden.value === "string" && hidden.value.length > 0) {
      return hidden.value;
    }
  } catch (e) {}
  try {
    if (window.turnstile && typeof window.turnstile.getResponse === "function") {
      const token = window.turnstile.getResponse();
      if (typeof token === "string" && token.length > 0) return token;
    }
  } catch (e) {}
  return null;
}
"""

_READ_DIAG_JS = r"""
() => {
  const hidden = document.querySelector('input[name^="cf-chl-widget-"][name$="_response"]');
  return {
    title: document.title || "",
    url: location.href,
    turnstileType: typeof window.turnstile,
    widgetResponseLen: hidden ? (hidden.value || "").length : -1,
    iframes: Array.from(document.querySelectorAll("iframe"))
        .map(f => f.src || "").filter(Boolean).slice(0, 8),
    inputs: Array.from(document.querySelectorAll("input"))
        .map(i => i.id || i.name || i.type).slice(0, 30),
    bodyText: (document.body ? document.body.innerText : "").slice(0, 300),
  };
}
"""


async def acquire_captcha_token(
    verify_url: str,
    timeout: float = 60.0,
    headless: bool = True,
) -> Dict[str, Any]:
    """打开 SheerID 页面并等待 Turnstile token。

    返回 dict：
      ok=True  -> {"ok": True, "token": str, "user_agent": str,
                   "cookies": {name: value}, "elapsed": float}
      ok=False -> {"ok": False, "error": str, "diagnostics": {...}, "elapsed": float}
    """
    started = time.time()
    result: Dict[str, Any] = {"ok": False, "error": "", "elapsed": 0.0}

    try:
        from camoufox.async_api import AsyncCamoufox
    except Exception as exc:  # pragma: no cover - 依赖缺失时给出明确提示
        result["error"] = f"camoufox 不可用: {exc}"
        result["elapsed"] = round(time.time() - started, 1)
        return result

    token: Optional[str] = None
    diagnostics: Dict[str, Any] = {}
    cookies: Dict[str, str] = {}
    ua = ""

    try:
        async with AsyncCamoufox(headless=headless, humanize=True, locale="en-US") as browser:
            context = await browser.new_context()
            page = await context.new_page()

            logger.info("打开 SheerID 页面获取 Turnstile token: %s", verify_url)
            await page.goto(verify_url, wait_until="domcontentloaded", timeout=60000)

            deadline = time.time() + timeout
            while time.time() < deadline:
                try:
                    token = await page.evaluate(_READ_TOKEN_JS)
                except Exception:
                    token = None
                if token:
                    break
                await page.wait_for_timeout(750)

            try:
                diagnostics = await page.evaluate(_READ_DIAG_JS)
            except Exception as exc:
                diagnostics = {"error": str(exc)}

            if token:
                try:
                    for c in await context.cookies():
                        cookies[c.get("name", "")] = c.get("value", "")
                except Exception as exc:
                    logger.warning("读取浏览器 cookie 失败: %s", exc)
                try:
                    ua = await page.evaluate("() => navigator.userAgent")
                except Exception:
                    ua = ""
    except Exception as exc:
        logger.exception("浏览器获取 captchaToken 失败: %s", exc)
        result["error"] = f"{type(exc).__name__}: {exc}"

    if token:
        logger.info(
            "获取到 Turnstile token（%d 字符，耗时 %.1fs）",
            len(token), time.time() - started,
        )
        result.update({
            "ok": True,
            "token": token,
            "user_agent": ua,
            "cookies": cookies,
            "diagnostics": diagnostics,
        })
    else:
        if not result["error"]:
            result["error"] = f"Timeout: 未在 {timeout:.0f}s 内获取 captchaToken"
            logger.warning("%s", result["error"])
        result["diagnostics"] = diagnostics

    result["elapsed"] = round(time.time() - started, 1)
    return result
