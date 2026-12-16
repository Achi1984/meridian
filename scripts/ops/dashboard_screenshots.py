"""Render MERIDIAN 11 headless for visual review (no real access, no private data).

- Serves v11/ from localhost and opens it in Chromium (Playwright).
- The private Meridian server (code.run) is never contacted: the access check is answered locally
  with 200 so the UI unlocks with a dummy test value; every other private read gets 503.
- Public GitHub data (paper-dashboard-data) is fetched for real so status tiles show current data.
Writes PNG screenshots into the folder given as argv[1].
"""
import os
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = "code.run"
TOKEN = os.environ.get("GH_TOKEN", "")


def serve():
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    httpd = ThreadingHTTPServer(("127.0.0.1", 8765), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def route(r):
    url = r.request.url
    if PRIVATE in url:
        if "portfolio-history" in url:
            return r.fulfill(status=200, content_type="application/json", body='{"points":[]}')
        return r.fulfill(status=503, body="{}")
    if url.startswith("https://api.github.com/") and TOKEN:
        headers = dict(r.request.headers, authorization="Bearer " + TOKEN)
        return r.continue_(headers=headers)
    return r.continue_()


def shoot(browser, out, name, viewport, mobile):
    ctx = browser.new_context(viewport=viewport, is_mobile=mobile, device_scale_factor=2 if mobile else 1,
                              locale="de-AT", timezone_id="Europe/Vienna")
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route("**/*", route)
    page.goto("http://127.0.0.1:8765/v11/index.html", wait_until="domcontentloaded")
    page.fill("#app-access-password", "screenshot-test")
    page.press("#app-access-password", "Enter")
    page.wait_for_selector("#app:not([hidden])", timeout=20000)
    page.wait_for_timeout(12000)
    page.screenshot(path=str(out / f"{name}-start.png"), full_page=False)
    panel = page.locator("#paper-status-panel")
    if panel.count():
        panel.evaluate("el => el.open = true")
        page.wait_for_timeout(1500)
        panel.screenshot(path=str(out / f"{name}-laufstatus.png"))
    page.screenshot(path=str(out / f"{name}-full.png"), full_page=True)
    tabs = page.locator("[role=tab], nav button")
    labels = [t.strip() for t in tabs.all_inner_texts()][:12]
    (out / f"{name}-info.txt").write_text("tabs: " + " | ".join(labels) + "\nerrors:\n" + "\n".join(errors[:30]))
    for i, label in enumerate(labels[:8]):
        try:
            tabs.nth(i).click(timeout=3000)
            page.wait_for_timeout(2500)
            page.screenshot(path=str(out / f"{name}-tab{i}.png"), full_page=not mobile)
        except Exception as e:  # tab not clickable in this layout
            errors.append(f"tab {label}: {e}")
    ctx.close()


def main(out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    httpd = serve()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            shoot(browser, out, "desktop", {"width": 1440, "height": 900}, False)
            shoot(browser, out, "mobile", {"width": 390, "height": 844}, True)
            browser.close()
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "screenshots")
