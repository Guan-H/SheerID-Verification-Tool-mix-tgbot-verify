"""
Camoufox 浏览器提交流程

SheerID 的 collectStudentPersonalInfo 步骤要求 Cloudflare Turnstile token，
纯 httpx 无法生成。本模块用 Camoufox（Firefox）打开验证页，真实填写表单并
点击提交，让页面自己完成人机校验后带着 captchaToken 提交。

返回 dict:
    {
        "ok": bool,              # 是否成功拿到 collectStudentPersonalInfo 的 200
        "status": int | None,    # 该请求的 HTTP 状态码
        "data": dict,            # 接口返回的 JSON（成功时含 currentStep）
        "error": str,            # 失败原因
        "diagnostics": {...},    # 调试信息（页面提示、关键请求等）
    }
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import random
import re
import time
from contextlib import AsyncExitStack
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class BrowserStopped(Exception):
    """浏览器流程被用户手动停止。"""

CH_MONTHS = ["一月", "二月", "三月", "四月", "五月", "六月",
             "七月", "八月", "九月", "十月", "十一月", "十二月"]
EN_MONTHS = ["January", "February", "March", "April", "May", "June",
             "July", "August", "September", "October", "November", "December"]
NUM_MONTHS = ["1月", "2月", "3月", "4月", "5月", "6月",
              "7月", "8月", "9月", "10月", "11月", "12月"]

# 国家项的多语言互转（页面语言由验证单 locale 决定，可能是 zh/en/ja/ru/kk）
# 2026-12-04 实测：KZ 单 locale=zh 时下拉项文字是「哈萨克斯坦」，旧代码只传
# "Kazakhstan" → 过滤后 0 项 → 回落到「美国」→ 学校下拉被限定为美国院校，
# Al-Farabi 永远搜不到，白跑 2.5 分钟。这里补齐 KZ 的中/英/俄/哈四语。
_COUNTRY_ALIASES = {
    "日本": "Japan", "Japan": "日本",
    "美国": "United States", "United States": "美国",
    "KZ": "哈萨克斯坦", "哈萨克斯坦": "Kazakhstan", "Kazakhstan": "哈萨克斯坦",
    "Казахстан": "哈萨克斯坦", "Қазақстан": "哈萨克斯坦",
}


_SCHOOL_STOPWORDS = {"at", "the", "of", "and", "campus", "main", "and"}


def _norm_key(text: str) -> str:
    lowered = (text or "").lower()
    words = [w for w in re.split(r"[\s\-,]+", lowered)
             if w and w not in _SCHOOL_STOPWORDS]
    ascii_key = re.sub(r"[^a-z0-9]+", "", "".join(words))
    if ascii_key:
        return ascii_key
    # 日文/中文校名：去掉空白与标点，保留文字本身（SheerID 日本下拉是日文名）
    return re.sub(r"[\s\-–—_,.、。・·()（）\[\]&/]+", "", lowered)


def _school_match(option_text: str, target: str) -> bool:
    """SheerID 下拉里的校名常与配置名不同（如 'University of California-San Diego' vs
    'University of California, San Diego'、'University of Illinois Urbana-Champaign' vs
    'University of Illinois at Urbana-Champaign'），去掉标点与 at/of/the 等词后比较。"""
    first = (option_text or "").split("\n")[0].strip()
    a, b = _norm_key(first), _norm_key(target)
    if not a or not b:
        return False
    if a == b or a.startswith(b) or b.startswith(a):
        return True
    from difflib import SequenceMatcher
    return SequenceMatcher(None, a, b).ratio() >= 0.9


def proxy_config() -> Optional[Dict[str, str]]:
    """把 SHEERID_PROXY 解析成 Playwright/Camoufox 的 proxy 参数。"""
    raw = os.getenv("SHEERID_PROXY", "").strip()
    if not raw:
        return None
    from urllib.parse import unquote, urlparse
    parsed = urlparse(raw if "://" in raw else f"http://{raw}")
    if not parsed.hostname or not parsed.port:
        logger.warning("SHEERID_PROXY 格式无效: %s", raw)
        return None
    config = {"server": f"{parsed.scheme}://{parsed.hostname}:{parsed.port}"}
    if parsed.username:
        config["username"] = unquote(parsed.username)
    if parsed.password:
        config["password"] = unquote(parsed.password)
    return config


def _camoufox_kwargs(headless: bool) -> Dict[str, Any]:
    proxy = proxy_config()
    region = os.getenv("SHEERID_REGION", "US").strip().upper()
    default_locale = "ja-JP" if region.startswith("JP") else "en-US"
    kwargs: Dict[str, Any] = {
        "headless": headless,
        "humanize": True,
        "os": "windows",
        "canvas_noise": False,
        "locale": os.getenv("SHEERID_BROWSER_LOCALE", "").strip() or default_locale,
    }
    if proxy:
        # geoip 让时区/语言/地理位置跟随代理出口 IP
        kwargs["proxy"] = proxy
        kwargs["geoip"] = True
    return kwargs

JS_OPTIONS = """(mid) => Array.from(document.querySelectorAll(`#${mid} [role=option]`))
    .map(o => o.innerText.trim())"""
JS_CLICK_OPT = """([mid, idx]) => {
  const el = document.querySelectorAll(`#${mid} [role=option]`)[idx];
  if (!el) return false;
  el.click();
  return true;
}"""
JS_SUBMIT_BOX = """() => {
  const pick = (b) => {
    if (!b) return null;
    b.scrollIntoView({ block: 'center' });
    const r = b.getBoundingClientRect();
    return { x: r.x + r.width / 2, y: r.y + r.height / 2, disabled: !!b.disabled,
             text: ((b.innerText || '') + ' ' + (b.getAttribute('aria-label') || '')).trim().slice(0, 80) };
  };
  const byText = Array.from(document.querySelectorAll('button'))
    .find(x => ((x.innerText || '') + (x.getAttribute('aria-label') || ''))
      .match(/验证我的学生身份|Verify my student|Verify my student status|Verify my status|Submit|提交/i));
  if (byText) return pick(byText);
  const inForm = Array.from(document.querySelectorAll('form button, button[type=submit]'))
    .find(b => b.offsetParent !== null && (b.innerText || '').trim());
  return pick(inForm);
}"""
JS_BUTTON_TEXTS = """() => Array.from(document.querySelectorAll('button'))
  .filter(b => b.offsetParent !== null)
  .map(b => ((b.innerText || '') + '|' + (b.getAttribute('aria-label') || '')).trim().slice(0, 60))
  .slice(0, 15)"""
JS_PAGE_TEXT = "() => (document.body.innerText || '').slice(0, 1200)"

# Turnstile 失败后右下角会出现「重试 / Retry」。不点它，提交按钮永远拿不到响应，
# 原来的循环只是把提交按钮点了 30 次（实测 clicks=30、status=None）。
JS_TURNSTILE_RETRY = """() => {
  const txt = (document.body.innerText || '');
  if (!/(无法确认您是真人|couldn.t verify you|verify you.re human|重试|重試|Retry)/i.test(txt)) return null;
  const cands = Array.from(document.querySelectorAll('button, a, div, span, [role=button]'));
  const hit = cands.find(e => {
    const t = ((e.innerText || '') + ' ' + (e.getAttribute('aria-label') || '')).trim();
    return /^(重试|重試|Retry|Try again)$/i.test(t);
  });
  if (!hit) return null;
  hit.scrollIntoView({ block: 'center' });
  const r = hit.getBoundingClientRect();
  if (r.width < 4 || r.height < 4) return null;
  return { x: r.x + r.width / 2, y: r.y + r.height / 2,
           text: (hit.innerText || '').trim().slice(0, 40) };
}"""

SUBMIT_URL_PART = "/step/collectStudentPersonalInfo"

# Turnstile 的完成标记：隐藏 input 里有值 = 浏览器已拿到 token。
# 之前不看这个就狂点提交（实测 clicks=26），每次重点都会让 widget 重新挑战，
# 真正的通过条件是「等它算完 → 只点一次」。
JS_TURNSTILE_TOKEN = """() => {
  const el = document.querySelector('input[name="cf-turnstile-response"]');
  const w = document.querySelector('.cf-turnstile, [data-sitekey]');
  let state = '';
  try { state = (w && (w.getAttribute('data-state') || w.dataset.state)) || ''; } catch (e) {}
  const frame = document.querySelector('iframe[src*="challenges.cloudflare.com"]');
  return { token_len: el ? (el.value || '').length : -1,
           state: state,
           has_frame: !!frame };
}"""


def build_verify_url(verification_id: str, program_id: str) -> str:
    locale = os.getenv("SHEERID_BROWSER_LOCALE", "").strip() or "en-US"
    # SheerID 的 program 白名单只认 "ja"（无地区后缀）；写 "ja-JP" 会被
    # inline_3.js 的 includes() 判无效并静默回退 en-US，所以这里归一化。
    # 浏览器层的 navigator.language 仍保留 ja-JP，两者是不同通道。
    if locale.lower().startswith("ja"):
        locale = "ja"
    return (f"https://services.sheerid.com/verify/{program_id}/"
            f"?verificationId={verification_id}&locale={locale}")


_RANK_FLOOR = 60.0


def _choose(texts: List[str], match, rank) -> Optional[int]:
    """在下拉项里挑一个下标。

    `rank` 优先：给它每个选项打分，取最高分且过阈值的。
    这点很关键 —— SheerID 同一所学校会有多个条目，例如

        Illinois Institute of Technology (Chicago, IL)   id=1520
        Illinois Institute of Technology (Mumbai, MH)    id=13164635

    旧的 `next(... if match(t))` 是「第一个匹配就选」，而接口返回顺序里
    Mumbai 排在 Chicago 前面，于是「美国名校」实际选成了印度校区 ——
    典型的自相矛盾信号。改成打分后由 `utils.sheerid_org.score` 决定，
    非美国州码的条目会被扣 45 分直接出局。
    """
    if rank is not None:
        best_i: Optional[int] = None
        best_s: Optional[float] = None
        for i, t in enumerate(texts):
            try:
                s = rank(t)
            except Exception:  # noqa: BLE001
                continue
            if s is None:
                continue
            if best_s is None or s > best_s:
                best_i, best_s = i, s
        if best_i is not None and best_s is not None and best_s >= _RANK_FLOOR:
            return best_i
        return None
    return next((i for i, t in enumerate(texts) if match(t)), None)


def _country_candidates(country_env: str, country_iso: str) -> List[tuple]:
    """构造国家下拉的尝试序列 [(typed, wanted, accept_single), ...]。

    ISO 码排第一：组件按 value 过滤，输入 "KZ" 只会剩 KZ 一项，DOM 只暴露
    本地化 label，所以 accept_single=True 直接选唯一项。随后依次试当前页面
    可能语言下的本地化名字（zh/en/ru/kk）。
    """
    pairs: List[tuple] = []
    seen: set = set()

    def _add(typed: str, wanted: tuple, single: bool = False) -> None:
        if typed and typed.lower() not in seen:
            seen.add(typed.lower())
            pairs.append((typed, wanted, single))

    iso = (country_iso or "").strip().upper()
    env = (country_env or "").strip()
    if iso:
        _add(iso, (), single=True)
    labels: List[str] = []
    for raw in (env, _COUNTRY_ALIASES.get(env, ""), _COUNTRY_ALIASES.get(iso, "")):
        if raw and raw not in labels:
            labels.append(raw)
    for label in labels:
        _add(label, (label.lower(),))
    return pairs


async def _pick_option(page, input_id: str, menu_id: str, typed: str,
                       match, label: str, rank=None,
                       accept_single: bool = False) -> Optional[str]:
    """打开下拉、按需输入筛选、点选匹配项。返回被选中的选项文本（失败返回 None）。

    accept_single=True 时，若筛选后恰好只剩 1 项就选它 —— 用于按 ISO 国家码
    输入（如 "KZ"）的场景：组件按 value 过滤，但 DOM 里只暴露本地化 label，
    无法用 label 匹配，唯一命中项即目标。
    """
    try:
        await page.wait_for_function(
            "([id]) => { const e = document.querySelector('#'+id);"
            " return !!e && !e.disabled; }",
            arg=[input_id], timeout=20000,
        )
        await page.focus(f"#{input_id}")
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        if typed:
            await page.keyboard.type(typed, delay=50)
        await page.wait_for_timeout(1000)

        texts: List[str] = []
        for _ in range(20):
            texts = await page.evaluate(JS_OPTIONS, menu_id)
            if texts:
                break
            await page.wait_for_timeout(500)
        logger.debug("[%s] %s options", label, len(texts))

        idx = _choose(texts, match, rank)
        if idx is None and accept_single and len(texts) == 1:
            idx = 0
        if idx is None:
            # 退一步：无筛选时打开菜单再找一次
            await page.evaluate(
                "(id) => { const e = document.querySelector('#'+id);"
                " const b = e && e.parentElement && e.parentElement.querySelector('button');"
                " if (b) b.click(); }", input_id)
            await page.wait_for_timeout(800)
            texts = await page.evaluate(JS_OPTIONS, menu_id)
            idx = _choose(texts, match, rank)
            if idx is None and accept_single and len(texts) == 1:
                idx = 0
        if idx is None:
            logger.warning("[%s] no matching option among %s", label, texts[:6])
            return None
        picked = texts[idx]
        await page.evaluate(JS_CLICK_OPT, [menu_id, idx])
        await page.wait_for_timeout(600)
        logger.info("[%s] picked: %s", label, (picked or "").replace("\n", " ")[:90])
        return picked
    except Exception as exc:  # noqa: BLE001
        logger.warning("[%s] pick failed: %s: %s", label, type(exc).__name__, exc)
        return None


async def _human_type(page, selector: str, text: str, *, stats: list) -> None:
    """逐字符输入，模拟真人节奏。

    为什么不能用 `page.fill()`：它是一次性把 value 写进去，页面上只会产生
    **1 次 input 事件、0 次 keydown/keyup**。任何一段前端埋点（
    `addEventListener('keydown'|'input'|'beforeinput')`）都能据此把脚本和
    真人分开——这是自动化唯一的、也是最便宜的暴露面。
    这里改成：先真实点击聚焦 → Ctrl+A 清空 → 逐字符 keydown/keyup →
    每字符 45~135ms、10% 概率插入一次长停顿（人打字会有思考卡顿）。
    """
    t0 = time.perf_counter()
    try:
        loc = page.locator(selector)
        await loc.scroll_into_view_if_needed()
        await loc.click()
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        for ch in text:
            await page.keyboard.type(ch)
            await asyncio.sleep(random.uniform(0.045, 0.135))
            if random.random() < 0.10:
                await asyncio.sleep(random.uniform(0.18, 0.45))
    except Exception as exc:  # noqa: BLE001
        logger.warning("[type] %s 逐字符输入失败，回退 fill: %s: %s",
                       selector, type(exc).__name__, exc)
        await page.fill(selector, text)
    finally:
        stats.append({
            "field": selector,
            "chars": len(text),
            "ms": int((time.perf_counter() - t0) * 1000),
        })


async def submit_student_info(
    *,
    verification_id: str,
    program_id: str,
    first_name: str,
    last_name: str,
    birth_date: str,
    email: str,
    organization_name: str,
    organization_aliases: Optional[List[str]] = None,
    headless: Optional[bool] = None,
    timeout: float = 120.0,
    email_link_waiter=None,
    confirm_delay_seconds: tuple = (0.0, 0.0),
    progress_cb=None,
    cancel_event=None,
) -> Dict[str, Any]:
    """在浏览器里填表并提交学生信息，等待 Turnstile 通过。

    progress_cb(stage: str) 可选：每个阶段回调一次，供后台页面显示"当前步骤"。
    cancel_event 可选：threading.Event，置位后在阶段边界抛 BrowserStopped 中止。
    """
    try:
        from camoufox.async_api import AsyncCamoufox
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"camoufox 不可用: {type(exc).__name__}: {exc}",
                "status": None, "data": {}, "diagnostics": {}}

    if headless is None:
        headless = os_bool("SHEERID_BROWSER_HEADLESS", True)

    year, month, day = birth_date.split("-")
    url = build_verify_url(verification_id, program_id)

    hits: List[tuple] = []
    submit_result: Dict[str, Any] = {}

    async def _on_response(resp):
        try:
            if SUBMIT_URL_PART in resp.url:
                method = ""
                try:
                    method = (resp.request.method or "").upper()
                except Exception:  # noqa: BLE001
                    method = ""
                if method != "POST":
                    # 页面加载时 jslib 也会命中该 URL，只有 POST 才是真正的提交
                    hits.append((resp.status, f"{method} {resp.url[:150]}"))
                    return
                hits.append((resp.status, f"POST-MATCH {resp.url[:170]}"))
                text = await resp.text()
                try:
                    payload = json.loads(text)
                except Exception:  # noqa: BLE001
                    payload = {"_text": text[:800]}
                submit_result.update(status=resp.status, data=payload,
                                     url=resp.url)
            elif any(k in resp.url for k in ("challenges.cloudflare.com",
                                             "sheerid.com/rest/v2",
                                             "turnstile")):
                hits.append((resp.status, resp.url[:160]))
        except Exception:  # noqa: BLE001
            pass

    diagnostics: Dict[str, Any] = {}
    def _progress(stage: str) -> None:
        if cancel_event is not None and cancel_event.is_set():
            raise BrowserStopped("用户手动停止")
        if progress_cb:
            try:
                progress_cb(stage)
            except Exception:  # noqa: BLE001
                pass
    engine = os.getenv("SHEERID_BROWSER_ENGINE", "camoufox").strip().lower()
    try:
        async with AsyncExitStack() as stack:
            if engine == "chrome":
                # 真 Chrome：TLS/HTTP2 栈与 UA 跟绝大多数真实用户一致。
                # Camoufox 是 Firefox 158，在 SheerID 这种以 Chrome 为主流样本的
                # 风控里属于少数派；两个引擎都留着，便于做 A/B。
                pw = await stack.enter_async_context(async_playwright())
                browser = await pw.chromium.launch(
                    headless=headless,
                    args=["--disable-blink-features=AutomationControlled",
                          "--no-first-run", "--no-default-browser-check"])
                ctx = await browser.new_context(
                    locale=os.getenv("SHEERID_BROWSER_LOCALE", "en-US"),
                    timezone_id="America/Los_Angeles",
                    viewport={"width": 1440, "height": 900},
                    device_scale_factor=1)
                # 抹掉 navigator.webdriver
                await ctx.add_init_script(
                    "Object.defineProperty(navigator,'webdriver',{get:()=>undefined});")
                page = await ctx.new_page()
                diagnostics["engine"] = "chrome"
            else:
                browser = await stack.enter_async_context(
                    AsyncCamoufox(**_camoufox_kwargs(headless)))
                page = await browser.new_page()
                diagnostics["engine"] = "camoufox"
            page.on("response", _on_response)
            _progress("打开验证页")
            await page.goto(url, wait_until="domcontentloaded", timeout=60000)
            _progress("等待表单加载")
            await page.wait_for_selector("#sid-country", timeout=60000)
            await page.wait_for_timeout(2000)
            _progress("选择国家和大学")

            country_ok = False
            country_env = os.getenv("SHEERID_COUNTRY", "").strip()
            country_iso = os.getenv("SHEERID_REGION", "").strip().upper()
            country_pairs = _country_candidates(country_env, country_iso)

            tried_countries: List[str] = []
            for typed, wanted, single in country_pairs:
                if typed in tried_countries:
                    continue
                tried_countries.append(typed)
                _progress(f"选择国家（{typed}）")
                country_ok = await _pick_option(
                    page, "sid-country", "sid-country-menu", typed,
                    lambda t, wanted=wanted: bool(wanted)
                    and t.split("\n")[0].strip().lower() in wanted,
                    f"country:{typed}", accept_single=single)
                if country_ok:
                    break
            if not country_ok:
                # 不再回落到「美国」——那会把学校搜索范围锁死在美国，
                # 用户选的国家等于被静默改掉。直接失败并带回下拉里有什么。
                try:
                    diagnostics["country_options"] = (
                        await page.evaluate(JS_OPTIONS, "sid-country-menu"))[:20]
                except Exception:  # noqa: BLE001
                    pass
                diagnostics["page_text"] = (await page.evaluate(JS_PAGE_TEXT))[-400:]
                return {"ok": False, "status": None, "data": {},
                        "error": f"国家下拉里找不到「{country_env or country_iso}」"
                                 f"（页面 locale 可能不支持该国家）",
                        "diagnostics": diagnostics}
            school_ok = False
            school_picked: Optional[str] = None
            aliases = [a for a in (organization_aliases or []) if a]

            def _rank_school(opt_text: str) -> Optional[float]:
                """给下拉项打分：命中规范名/别名，且城市与州码一致者最高。"""
                first = (opt_text or "").split("\n")[0].strip()
                if not first:
                    return None
                try:
                    from utils.sheerid_org import score as org_score
                except Exception:  # noqa: BLE001
                    return 50.0 if _school_match(first, organization_name) else None
                best_val = org_score(first, organization_name)
                for a in aliases:
                    best_val = max(best_val, org_score(first, a))
                return best_val

            base_names = [organization_name] + [a for a in aliases if a != organization_name]
            typed_variants: List[str] = []
            for bname in base_names:
                for candidate in (bname, bname.replace(",", "")):
                    if candidate and candidate not in typed_variants:
                        typed_variants.append(candidate)
                base = re.sub(r"\s+at\s+.*$", "", bname, flags=re.I).strip()
                if base and base not in typed_variants:
                    typed_variants.append(base)
                sig_words = [w for w in re.split(r"[\s,]+", bname)
                             if w and w.lower() not in _SCHOOL_STOPWORDS]
                for n in (2, 1):
                    if len(sig_words) >= n:
                        variant = " ".join(sig_words[-n:])
                        if variant not in typed_variants:
                            typed_variants.append(variant)
            for i, typed in enumerate(typed_variants, 1):
                _progress(f"选择学校 {i}/{len(typed_variants)}（{typed[:24]}）")
                picked = await _pick_option(
                    page, "sid-college-name", "sid-org-list-menu", typed,
                    lambda t: _school_match(t, organization_name)
                    or any(_school_match(t, a) for a in aliases),
                    f"school:{typed}", rank=_rank_school)
                if picked:
                    school_ok = True
                    school_picked = picked.replace("\n", " ").strip()
                    break
            zh_month = CH_MONTHS[int(month) - 1]
            _progress("填写出生日期和姓名邮箱")
            num_month = NUM_MONTHS[int(month) - 1]
            en_month = EN_MONTHS[int(month) - 1]
            month_ok = await _pick_option(
                page, "sid-birthdate__month", "sid-birthdate__month-menu",
                zh_month[:1],
                lambda t, zh=zh_month: t.split("\n")[0].strip() == zh,
                "month-zh")
            if not month_ok:
                month_ok = await _pick_option(
                    page, "sid-birthdate__month", "sid-birthdate__month-menu",
                    num_month,
                    lambda t, nm=num_month: t.split("\n")[0].strip() == nm,
                    "month-num")
            if not month_ok:
                month_ok = await _pick_option(
                    page, "sid-birthdate__month", "sid-birthdate__month-menu",
                    en_month,
                    lambda t, en=en_month: t.split("\n")[0].strip().lower() == en.lower(),
                    "month-en")

            typed_stats = []
            for field, value in (
                ("#sid-birthdate-day", day),
                ("#sid-birthdate-year", year),
                ("#sid-first-name", first_name),
                ("#sid-last-name", last_name),
                ("#sid-email", email),
            ):
                await _human_type(page, field, str(value), stats=typed_stats)
            diagnostics["typed"] = typed_stats

            form_ok = country_ok and school_ok and month_ok
            diagnostics["form"] = {"country": country_ok, "school": school_ok,
                                   "month": month_ok}
            # 记下真正被点中的院校条目 —— 它是判断「有没有选错校区」的唯一证据
            if school_picked:
                diagnostics["school_picked"] = school_picked
            if country_ok:
                diagnostics["country_picked"] = str(country_ok).replace("\n", " ").strip()

            if not form_ok:
                diagnostics["page_text"] = (await page.evaluate(JS_PAGE_TEXT))[-400:]
                return {"ok": False, "status": None, "data": {},
                        "error": "表单填写不完整", "diagnostics": diagnostics}

            # 提交：等 Turnstile 自己算完再点一次，别连点
            # —— 连点会重置 widget，实测 26 次点击反而一次都没通过。
            _progress("等待人机校验（Turnstile，可能需 30-90 秒）")
            token_len = -1
            state = ""
            box_clicks = 0
            for i in range(24):  # 最长 ~48s，只在开始阶段等，不点击提交
                if cancel_event is not None and cancel_event.is_set():
                    raise BrowserStopped("用户手动停止")
                try:
                    tt = await page.evaluate(JS_TURNSTILE_TOKEN) or {}
                except Exception:  # noqa: BLE001
                    tt = {}
                token_len = int(tt.get("token_len", -1))
                state = str(tt.get("state") or "")
                if token_len > 0:
                    break
                # 交互式挑战：Turnstile 的复选框在跨域 iframe 里，必须进 frame 里点，
                # 否则 token 永远是 0（实测 turnstile_token_len=0 反复重启挑战）。
                if i >= 3 and box_clicks < 3 and i % 2 == 1:
                    for fr in page.frames:
                        if "challenges.cloudflare.com" not in (fr.url or ""):
                            continue
                        try:
                            await fr.click("input[type=checkbox]", timeout=2500)
                            box_clicks += 1
                            logger.info("[turnstile] 点复选框（%s 次）", box_clicks)
                            break
                        except Exception:  # noqa: BLE001
                            try:
                                await fr.click("body", position={"x": 26, "y": 26},
                                               timeout=2000)
                                box_clicks += 1
                                logger.info("[turnstile] 点 iframe 左上（%s 次）", box_clicks)
                                break
                            except Exception:  # noqa: BLE001
                                continue
                await page.wait_for_timeout(2000)
            diagnostics["turnstile_token_len"] = token_len
            diagnostics["turnstile_state"] = state
            diagnostics["turnstile_box_clicks"] = box_clicks
            if token_len > 0:
                logger.info("[turnstile] 已拿到 token（%s 字节），准备提交", token_len)
            else:
                logger.warning("[turnstile] 48s 内未拿到 token（state=%r），仍尝试点击", state)

            deadline = time.monotonic() + timeout
            clicks = 0
            while time.monotonic() < deadline:
                if cancel_event is not None and cancel_event.is_set():
                    raise BrowserStopped("用户手动停止")
                if submit_result.get("status"):
                    break
                # 先看有没有 Turnstile 的「重试」——有就先点它，否则下面只会重复点提交
                if clicks >= 1:
                    rt = await page.evaluate(JS_TURNSTILE_RETRY)
                    if rt:
                        diagnostics["turnstile_retry"] = \
                            diagnostics.get("turnstile_retry", 0) + 1
                        logger.info("[turnstile] 点「%s」(第 %s 次)",
                                    rt.get("text") or "retry",
                                    diagnostics["turnstile_retry"])
                        await page.mouse.click(rt["x"], rt["y"])
                        await page.wait_for_timeout(9000)
                        continue
                if clicks >= 3:
                    # 已经点过 3 次还没响应说明这一轮不会成，别再空转
                    break
                box = await page.evaluate(JS_SUBMIT_BOX)
                if box and not box["disabled"]:
                    await page.mouse.click(box["x"], box["y"])
                    clicks += 1
                    # 点完给页面 12s 去发请求（原来 4s，太短，导致误判失败后连点）
                    await page.wait_for_timeout(12000)
                else:
                    await page.wait_for_timeout(2000)
            diagnostics["clicks"] = clicks
            _progress("提交身份信息")
            diagnostics["hits"] = hits[-8:]
            diagnostics["page_text"] = (await page.evaluate(JS_PAGE_TEXT))[-500:]
            if clicks == 0:
                try:
                    diagnostics["buttons"] = await page.evaluate(JS_BUTTON_TEXTS)
                except Exception:  # noqa: BLE001
                    pass

            status = submit_result.get("status")
            data = submit_result.get("data") or {}
            if not status:
                # 兜底：页面已经切到「查看您的电子邮件」也说明提交成功了（只是没抓到响应）
                try:
                    page_now = (await page.evaluate(JS_PAGE_TEXT) or "").lower()
                except Exception:  # noqa: BLE001
                    page_now = ""
                if any(k in page_now for k in ("check your email", "查看您的电子邮件",
                                               "查看您的邮箱", "confirmation link",
                                               "confirmation email")):
                    logger.info("检测到邮箱确认页面，视为提交成功")
                    status = 200
                    data = {"currentStep": "emailLoop"}
                    submit_result.update(status=status, data=data)
            if status == 200 and data.get("currentStep") != "error":
                # 若进入 emailLoop 且提供了读信回调：在同一个浏览器会话里等待邮件、
                # 打开确认链接（保持同一指纹/设备，避免被判欺诈）。
                if data.get("currentStep") == "emailLoop" and email_link_waiter:
                    delay = random.uniform(*confirm_delay_seconds)
                    if delay > 1:
                        logger.info("[confirm] 模拟人工等待 %.0fs 后再打开邮件链接", delay)
                        await asyncio.sleep(delay)
                    try:
                        link = await email_link_waiter()
                    except Exception as exc:  # noqa: BLE001
                        link = None
                        diagnostics["confirm_error"] = f"{type(exc).__name__}: {exc}"
                    if link:
                        diagnostics["confirm_url_input"] = link[:180]
                        await page.goto(link, wait_until="domcontentloaded", timeout=60000)
                        await page.wait_for_timeout(9000)
                        diagnostics["confirm_url"] = page.url
                        diagnostics["confirm_text"] = (await page.evaluate(JS_PAGE_TEXT))[-500:]
                    else:
                        diagnostics["confirm_link_missing"] = True
                return {"ok": True, "status": status, "data": data,
                        "error": "", "diagnostics": diagnostics}
            detail = ", ".join(str(x) for x in (data.get("errorIds") or [])) \
                or str(data.get("systemErrorMessage") or data.get("_text") or "")[:200]
            return {"ok": False, "status": status, "data": data,
                    "error": f"Turnstile/提交未通过: HTTP {status} {detail}".strip(),
                    "diagnostics": diagnostics}
    except Exception as exc:  # noqa: BLE001
        logger.exception("browser submit failed")
        return {"ok": False, "status": None, "data": {},
                "error": f"浏览器流程异常: {type(exc).__name__}: {exc}",
                "diagnostics": diagnostics}


def os_bool(name: str, default: bool) -> bool:
    import os
    raw = os.getenv(name, "").strip().lower()
    if not raw:
        return default
    return raw not in ("0", "false", "no", "off")


async def open_confirm_link(link: str, headless: Optional[bool] = None,
                            wait_seconds: float = 12.0) -> Dict[str, Any]:
    """用浏览器打开 SheerID 邮件里的确认链接（前端 JS 才会真正推进状态）。"""
    try:
        from camoufox.async_api import AsyncCamoufox
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"camoufox 不可用: {type(exc).__name__}: {exc}"}

    if headless is None:
        headless = os_bool("SHEERID_BROWSER_HEADLESS", True)
    try:
        async with AsyncCamoufox(**_camoufox_kwargs(headless)) as browser:
            page = await browser.new_page()
            await page.goto(link, wait_until="domcontentloaded", timeout=60000)
            await page.wait_for_timeout(int(wait_seconds * 1000))
            text = await page.evaluate(JS_PAGE_TEXT)
            return {"ok": True, "final_url": page.url,
                    "page_text": (text or "")[-600:]}
    except Exception as exc:  # noqa: BLE001
        logger.exception("open confirm link failed")
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
