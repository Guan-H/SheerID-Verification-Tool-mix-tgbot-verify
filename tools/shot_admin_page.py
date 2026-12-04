"""Screenshot the admin template-library page (requires the app running on PORT)."""
import os
import pathlib
import sys
from playwright.sync_api import sync_playwright

BASE = 'http://127.0.0.1:8087'
PASSWORD = os.environ.get("ADMIN_WEB_PASSWORD", "")
OUT = pathlib.Path(r'one-verify-tool\test_output\final\_admin_template_library.png')

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 1500, 'height': 1000})
    pg.goto(BASE + '/login', wait_until='networkidle')
    pg.fill('input[name=password]', PASSWORD)
    pg.click('button[type=submit]')
    pg.wait_for_load_state('networkidle')
    pg.goto(BASE + '/template-library', wait_until='networkidle')
    pg.evaluate('window.scrollTo(0, document.body.scrollHeight)')
    pg.wait_for_timeout(1500)
    imgs = pg.eval_on_selector_all(
        'img', 'els => els.map(e => [e.getAttribute("src"), e.naturalWidth])')
    for src, w in imgs:
        print(f'  {w:>4}px  {src}')
    pg.screenshot(path=str(OUT), full_page=True)
    print('shot bytes:', OUT.stat().st_size)
    b.close()
