"""Smoke test for the admin /template-library page.

Renders the page through Flask's test client with an authenticated session,
writes the HTML to one-verify-tool/test_output/_template_library.html, and
verifies the seal cache actually produced one PNG per school.

    & .\\venv\\Scripts\\python.exe tools\\smoke_template_library.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

OUT = BASE / "one-verify-tool" / "test_output"
OUT.mkdir(parents=True, exist_ok=True)
SEALS = BASE / "admin_web" / "static" / "generated" / "seals"

from admin_web.app import app  # noqa: E402

app.config.update(TESTING=True)

failures: list[str] = []

with app.test_client() as client:
    with client.session_transaction() as sess:
        sess["admin"] = 1
        sess["csrf"] = "smoke-csrf-token"

    resp = client.get("/template-library")
    print(f"GET /template-library -> {resp.status_code} ({len(resp.data)} bytes)")
    if resp.status_code != 200:
        raise SystemExit(f"[FAIL] expected 200, got {resp.status_code}")

    html = resp.data.decode("utf-8", errors="replace")
    (OUT / "_template_library.html").write_text(html, encoding="utf-8")

    # 1. every school in the registry must appear as a card
    from utils import university_registry as ureg

    for key in ureg.all_keys():
        short = ureg.UNIVERSITIES[key].short_name
        if short not in html:
            failures.append(f"school card missing from HTML: {key} ({short})")

    # 2. no Jinja leftovers, no traceback leakage
    for bad in ("{{", "{%", "Traceback (most recent call last)"):
        if bad in html:
            failures.append(f"unrendered template artifact in HTML: {bad!r}")

    # 3. one seal PNG per school, non-trivial size
    if not SEALS.is_dir():
        failures.append(f"seal cache dir not created: {SEALS}")
    else:
        pngs = sorted(SEALS.glob("*.png"))
        print(f"seal cache: {len(pngs)} file(s) in {SEALS.relative_to(BASE)}")
        for p in pngs:
            size = p.stat().st_size
            print(f"  {p.name:<20} {size:>7} bytes")
            if size < 4000:
                failures.append(f"seal PNG suspiciously small: {p.name} ({size}B)")
        missing = [k for k in ureg.all_keys()
                   if not (SEALS / f"{k}.png").is_file()]
        if missing:
            failures.append(f"missing seal PNGs: {missing}")

    # 4. seal images must be referenced by the page
    refs = set(re.findall(r"generated/seals/([a-z]+)\.png", html))
    print(f"page references {len(refs)} seal image(s): {sorted(refs)}")
    if not refs:
        failures.append("page references no seal images")

    # 5. nav link must be present and active
    if "校方模板库" not in html:
        failures.append("sidebar nav link '校方模板库' missing")
    if "nav" in html and 'active' not in html:
        failures.append("no active nav state rendered")

    # 6. source URLs must be clickable, i.e. provenance is visible on the page
    n_links = len(re.findall(r'href="https?://', html))
    print(f"external source links rendered: {n_links}")
    if n_links < 8:
        failures.append(f"expected >=8 provenance links on the page, found {n_links}")

print()
if failures:
    print("[FAIL]")
    for f in failures:
        print("  -", f)
    raise SystemExit(1)
print("[PASS] /template-library renders with live seal previews and provenance links")
