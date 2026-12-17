"""Render MERIDIAN 11 headless for visual review (no real access, no private data).

- Serves v11/ from localhost and opens it in Chromium (Playwright).
- The private Meridian server (code.run) is never contacted: the access check is answered locally
  with 200 so the UI unlocks with a dummy test value; every other private read gets 503.
- Public GitHub data (paper-dashboard-data) is fetched for real so status tiles show current data.
Writes PNG screenshots into the folder given as argv[1].
"""
import os
import re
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


ALLOWED = ("http://127.0.0.1:8765/", "https://api.github.com/", "https://raw.githubusercontent.com/")
SEEN = set()


def route(r):
    url = r.request.url
    SEEN.add(url.split("/")[2] if "://" in url else url)
    if PRIVATE in url:
        if "portfolio-history" in url:
            return r.fulfill(status=200, content_type="application/json", body='{"points":[]}')
        return r.fulfill(status=503, body="{}")
    if url.startswith("https://api.github.com/") and TOKEN:
        headers = dict(r.request.headers, authorization="Bearer " + TOKEN)
        return r.continue_(headers=headers)
    if url.startswith(ALLOWED):
        return r.continue_()
    return r.abort()  # allowlist: every other host is blocked


FINDINGS = []  # code-level: page exceptions, overlong lines (fail the run)
NOTES = []  # data-dependent: rows without data, tab timeouts (reported only)


def shoot(browser, out, name, viewport, mobile):
    ctx = browser.new_context(viewport=viewport, is_mobile=mobile, device_scale_factor=2 if mobile else 1,
                              locale="de-AT", timezone_id="Europe/Vienna", service_workers="block")
    ctx.route("**/*", route)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://127.0.0.1:8765/v11/index.html", wait_until="domcontentloaded")
    page.fill("#app-access-password", "screenshot-test")
    page.press("#app-access-password", "Enter")
    page.wait_for_selector("#app:not([hidden])", timeout=20000)
    page.wait_for_timeout(12000)
    page.screenshot(path=str(out / f"{name}-start.png"), full_page=False)
    for tab in ("Command", "Depot", "Bots", "Strategien"):
        try:
            page.get_by_role("button", name=tab, exact=False).first.click(timeout=4000)
            page.wait_for_timeout(4000)
            page.screenshot(path=str(out / f"{name}-{tab.lower()}.png"), full_page=True)
            panel = page.locator("#paper-status-panel")
            if tab == "Bots" and panel.count() and panel.is_visible():
                panel.evaluate("el => el.open = true")
                page.wait_for_timeout(2000)
                panel.screenshot(path=str(out / f"{name}-laufstatus.png"))
                # Demo rows only (the folded legacy block is ignored).
                NOTES.extend(f"{name}: Laufstatus ohne Daten: {t}" for t in panel.evaluate(
                    "el => [...el.querySelectorAll('[data-status-rows] > div')]"
                    ".filter(r => /Laufdaten fehlen/.test(r.innerText)).map(r => r.querySelector('strong')?.innerText || '?')"))
            if tab == "Strategien":
                FINDINGS.extend(f"{name}: Heute-Karte Zeile zu lang ({len(t)} Zeichen): {t[:60]}…" for t in page.evaluate(
                    "() => [...document.querySelectorAll('.meridian-today .today-row p')].map(p => p.innerText)")
                    if len(t) > 120)
        except Exception as e:
            errors.append(f"{tab}: {type(e).__name__}: {str(e)[:200]}")
    (out / f"{name}-info.txt").write_text("errors:\n" + "\n".join(errors[:40]))
    FINDINGS.extend(f"{name}: Seitenfehler: {e[:160]}" for e in errors if not re.match(r"(Command|Depot|Bots|Strategien): ", e))
    NOTES.extend(f"{name}: {e[:160]}" for e in errors if re.match(r"(Command|Depot|Bots|Strategien): ", e))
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
    (out / "hosts.txt").write_text("\n".join(sorted(SEEN)))
    report = "\n".join(["Befunde:", *FINDINGS, "Hinweise (datenabhängig):", *NOTES])
    (out / "findings.txt").write_text(report)
    print(report)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write("```\n" + report + "\n```\n")
    if FINDINGS and os.environ.get("FAIL_ON_FINDINGS") == "1":
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "screenshots")
