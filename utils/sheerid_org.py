"""SheerID 组织（院校）解析器 —— 从平台公开接口拿到「真名 + 真 id」。

为什么必须有这个模块
--------------------
SheerID 下拉框里的院校名是它的**规范名**，格式固定为 `Name (City, ST)`：

    Illinois Institute of Technology (Chicago, IL)      id=1520
    Illinois Institute of Technology (Mumbai, MH)       id=13164635   ← 同一所学校的海外校区
    Pennsylvania State University-Main Campus (University Park, PA)   id=2565
    Pennsylvania State University-College of Medicine (Hershey, PA)   id=2560

而我们的配置里写的是 `Illinois Institute of Technology`、`Pennsylvania State University`
这种没有城市后缀的串。`browser_flow._school_match` 用的是
`a == b or a.startswith(b) or b.startswith(a)`，于是 **Mumbai 和 Chicago 两个条目
都会命中，代码取"第一个"** —— 传过去的又是"美国名校"，选中的却可能是印度校区。
这属于典型的自相矛盾信号，很可能就是 fraudRulesReject 的直接来源。

所以提交前必须先解析出规范名，用规范名去填表，并且把真正被选中的下拉项记下来。

接口（实测 2026-12-01）
----------------------
    GET https://services.sheerid.com/rest/v2/program/{programId}/organization?name=QUERY
        200 → [{"id":1520,"name":"Illinois Institute of Technology (Chicago, IL)",
                "idExtended":null,"source":null}, ...]
    参数名只认 `name`；`query/q/searchText/term/keyword/text` 都会返回全量列表（忽略过滤）。

用法
----
    from utils.sheerid_org import resolve, best
    resolve("Illinois Institute of Technology")   # -> 候选列表（带 us 标记与得分）
    best("Illinois Institute of Technology")      # -> (id, name) 或 None
"""
from __future__ import annotations

import json
import os
import re
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_PROGRAM_ID = "67c8c14f5f17a83b745e3f82"
API = "https://services.sheerid.com/rest/v2/program/{pid}/organization"

# 美国 50 州 + DC + 波多黎各。用于给「(City, ST)」后缀打分：
# 是这些就让候选靠前，是 MH/KA/ON 之类就让候选靠后。
US_STATES = {
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID",
    "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO",
    "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA",
    "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "PR",
}

_STOP = {"at", "the", "of", "and", "campus"}
_CACHE_DIR = Path(__file__).resolve().parent.parent / "data" / "cache"


def _norm(text: str) -> str:
    """归一化到「小写、去标点、去停用词」的紧凑串。

    注意：旧实现用 `[^a-z0-9]` 过滤，会把 `立命館大学` 整串删空 —— 于是
    `score()` 直接返回 -1000，日文校名永远解析不出来。这里改成按 Unicode
    判 `isalnum()`，中日文、带重音的拉丁字母都能保留。
    """
    t = unicodedata.normalize("NFKD", (text or "").strip())
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    words = [w for w in re.split(r"[\s\-,]+", t) if w and w not in _STOP]
    joined = "".join(words)
    kept = "".join(c for c in joined if c.isalnum())
    return kept


def _looks_cjk(text: str) -> bool:
    """判断是不是中日韩文本（用来决定要不要强求美国州码）。"""
    return any(
        "\u3040" <= c <= "\u30ff"      # 平假名 / 片假名
        or "\u3400" <= c <= "\u4dbf"   # CJK 扩展 A
        or "\u4e00" <= c <= "\u9fff"   # CJK 基本区
        or "\uac00" <= c <= "\ud7af"   # 谚文
        for c in (text or "")
    )


def _suffix_code(name: str) -> Optional[str]:
    """取「(City, ST)」里的 ST。取不到返回 None。"""
    m = re.search(r"\(([^()]+)\)\s*$", name or "")
    if not m:
        return None
    tail = m.group(1)
    if "," in tail:
        tail = tail.rsplit(",", 1)[1]
    code = tail.strip().upper()
    return code if 2 <= len(code) <= 6 else None


def _core(name: str) -> str:
    """去掉末尾的「(City, ST)」，只留主名。"""
    return re.sub(r"\([^()]*\)\s*$", "", name or "").strip()


def score(candidate_name: str, target: str, city_hint: Optional[str] = None) -> float:
    """给一个候选名打分。分数越高越该被选中。

    比较的是**主名**（去掉 `(City, ST)`），否则城市后缀会干扰判断。四条实测规律：
      1. `-Main Campus` 是主校区，必须压过各分校（`-Penn State York` 之类）；
      2. 分校条目多出来的是 `-Penn State X` / `-College of X`，要扣分；
      3. 后缀是 `MH`（印度马邦）这类非美国州码的，直接重罚 —— 这正是
         「美国名校 + 印度校区」自相矛盾的来源；
      4. 传 `city_hint` 时，命中该城市的候选大幅加分 —— 用来区分
         `University of Michigan-Flint` 和 `-Ann Arbor` 这类同前缀分校。
    """
    core = _core(candidate_name)
    a, b = _norm(core), _norm(_core(target))
    if not a or not b:
        return -1000.0
    s = 0.0
    if a == b:
        s += 100.0
    elif a.startswith(b):
        extra = a[len(b):]
        s += 80.0 - min(30.0, len(extra) * 1.2)
        if extra.startswith("maincampus"):
            s += 18.0          # 主校区：不加"分校"罚分，反而加分
        else:
            s -= 6.0           # 分校/学院
    elif b in a:
        s += 55.0
    else:
        from difflib import SequenceMatcher
        ratio = SequenceMatcher(None, a, b).ratio()
        s += max(0.0, (ratio - 0.85)) * 200.0
    code = _suffix_code(candidate_name)
    if code:
        if code in US_STATES:
            s += 25.0
        elif code.isascii():
            s -= 45.0          # 印度 MH / 加拿大 ON 这类：同名异国分校
        else:
            s += 10.0          # 「京都府」「茨木市」这类本国地址，不该扣分
    if city_hint:
        h = _norm(city_hint)
        if h and (h in a or h in _norm(candidate_name)):
            s += 30.0
    return s


def resolve(
    query: str,
    *,
    program_id: str = DEFAULT_PROGRAM_ID,
    proxy: Optional[str] = None,
    use_cache: bool = True,
    timeout: float = 25.0,
    city_hint: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """查 SheerID 的院校列表，返回带 `score`/`us` 的候选（按分数降序）。"""
    if not query or not query.strip():
        return []
    _CACHE_DIR.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "_", query.lower()).strip("_")[:60]
    cache = _CACHE_DIR / f"org_{program_id[:8]}_{slug}.json"
    raw: Optional[List[Dict[str, Any]]] = None

    if use_cache and cache.exists():
        try:
            raw = json.loads(cache.read_text(encoding="utf-8")).get("items")
        except Exception:  # noqa: BLE001
            raw = None

    if raw is None:
        import httpx

        px = proxy if proxy is not None else os.getenv("SHEERID_PROXY", "").strip() or None
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36"
            ),
            "Accept": "application/json, text/plain, */*",
            "Origin": "https://services.sheerid.com",
            "Referer": f"https://services.sheerid.com/verify/{program_id}/",
        }
        with httpx.Client(proxy=px, timeout=timeout, headers=headers) as client:
            resp = client.get(API.format(pid=program_id), params={"name": query})
        if resp.status_code != 200:
            return []
        try:
            raw = resp.json()
        except Exception:  # noqa: BLE001
            return []
        if use_cache:
            try:
                cache.write_text(json.dumps({"query": query, "items": raw},
                                            ensure_ascii=False), encoding="utf-8")
            except Exception:  # noqa: BLE001
                pass

    out: List[Dict[str, Any]] = []
    for item in raw or []:
        name = (item or {}).get("name") or ""
        if not name:
            continue
        out.append({
            "id": item.get("id"),
            "name": name,
            "code": _suffix_code(name),
            "us": _suffix_code(name) in US_STATES,
            "score": round(score(name, query, city_hint), 2),
        })
    out.sort(key=lambda d: d["score"], reverse=True)
    return out


def best(
    query: str,
    *,
    program_id: str = DEFAULT_PROGRAM_ID,
    proxy: Optional[str] = None,
    require_us: bool = True,
    min_score: float = 60.0,
    city_hint: Optional[str] = None,
) -> Optional[Tuple[Any, str]]:
    """返回 (org_id, 规范名)。require_us=True 时只会挑「(City, ST) 是美国州」的候选。"""
    for cand in resolve(query, program_id=program_id, proxy=proxy, city_hint=city_hint):
        if require_us and not cand["us"]:
            continue
        if cand["score"] < min_score:
            continue
        return cand["id"], cand["name"]
    return None


def city_of(address: str) -> Optional[str]:
    """从 '500 S. State Street, Ann Arbor, MI 48109' 里抠出城市名。"""
    if not address:
        return None
    parts = [p.strip() for p in address.split(",") if p.strip()]
    for part in reversed(parts):
        if re.match(r"^[A-Z]{2}\s*\d{5}", part):
            continue
        if re.match(r"^\d", part):
            continue
        if part:
            return part
    return None


def best_for_school(
    key: str,
    *,
    program_id: str = DEFAULT_PROGRAM_ID,
    proxy: Optional[str] = None,
) -> Optional[Tuple[Any, str]]:
    """按项目的学校 key（psu/iit/…）解析 SheerID 规范名，城市取自注册表的通讯地址。"""
    try:
        from utils import university_registry as ureg

        spec = ureg.get(key)
    except Exception:  # noqa: BLE001
        spec = None
    if spec is None:
        return None
    hint = city_of(getattr(spec, "mailing_address", "") or "")
    return best(spec.legal_name, program_id=program_id, proxy=proxy, city_hint=hint)


if __name__ == "__main__":  # 手工验证：python -m utils.sheerid_org "Illinois Institute of Technology"
    import sys

    for q in (sys.argv[1:] or ["Illinois Institute of Technology"]):
        print(f"--- {q}")
        for c in resolve(q):
            flag = "US" if c["us"] else "--"
            print(f"  [{flag}] score={c['score']:7.2f} id={str(c['id']):10} {c['name']}")
        print("  best =", best(q))
