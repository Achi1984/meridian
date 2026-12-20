"""Read-only browser QA for published V12 route. No credentials or exchange calls."""
from collections import Counter
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
import json
import re
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[2]
report = json.loads((root / "v12-snapshot/output/report.json").read_text())
counts = Counter(x["phase"] for x in report["research"]["rows"])
assert counts
screenshots = root / "v12-screenshots"
screenshots.mkdir(exist_ok=True)
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=root))
Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_port}"
source = re.compile(r"^https://raw\.githubusercontent\.com/Achi1984/meridian/v12-data/output/report\.json(?:\?.*)?$")
try:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width, height in [(320, 740), (390, 844), (430, 932), (1280, 900)]:
            page = browser.new_page(viewport={"width": width, "height": height})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route(source, lambda route: route.fulfill(json=report, headers={"Access-Control-Allow-Origin": "*"}))
            page.goto(base + "/v12/")
            page.locator("#data").wait_for(state="visible")
            assert page.locator("#metrics .card").count() == 4
            assert page.locator('a[href="../v11/"]').count() == 1
            for phase, n in counts.items():
                page.select_option("#phase", phase)
                assert page.locator("#results tbody tr").count() == n, (phase, n)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width, phase)
            selection = "quant" if "quant" in counts else next(iter(counts))
            page.select_option("#phase", selection)
            page.select_option("#sort", "drawdown")
            assert page.locator("#sort").input_value() == "drawdown"
            page.screenshot(path=str(screenshots / f"v12-{width}.png"), full_page=True)
            page.locator("#refresh").click()
            page.wait_for_function("!document.getElementById('refresh').disabled")
            assert page.locator("#phase").input_value() == selection
            assert not errors, errors
            print(f"PASS {width}px · no horizontal overflow · all phases and refresh")
            page.close()
        page = browser.new_page(viewport={"width":390,"height":844})
        page.route(source, lambda route:route.fulfill(status=503, headers={"Access-Control-Allow-Origin":"*"}))
        page.goto(base + "/v12/")
        page.wait_for_function("document.querySelector('#notice').dataset.state === 'error'")
        assert page.locator("#data").is_hidden()
        page.set_input_files("#file", str(root / "v12-snapshot/output/report.json"))
        page.locator("#data").wait_for(state="visible")
        assert "Manuell" in page.locator("#notice").inner_text() or "Zeitstempel" in page.locator("#notice").inner_text()
        stale = dict(report, as_of="2020-01-01T00:00:00Z")
        page.set_input_files("#file", {"name":"old.json", "mimeType":"application/json", "buffer":json.dumps(stale).encode()})
        page.wait_for_function("document.querySelector('#notice').dataset.state === 'warning'")
        page.set_input_files("#file", {"name":"bad.json","mimeType":"application/json","buffer":b'INVALID'})
        page.wait_for_function("document.querySelector('#notice').dataset.state === 'error'")
        assert page.locator("#data").is_visible()
        assert 'href="../v12/"' in (root / "v11/index.html").read_text()
        print("PASS offline import, stale warning, last valid report retained, V11 backlink")
        browser.close()
finally:
    server.shutdown()
