from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
import json
report=json.loads(Path('v12-snapshot/output/report.json').read_text())
http=ThreadingHTTPServer(('127.0.0.1',8765),SimpleHTTPRequestHandler)
Thread(target=http.serve_forever,daemon=True).start()
out=Path('screens');out.mkdir(exist_ok=True)
base='http://127.0.0.1:8765/'
hits=[]
def route(r):
    url=r.request.url
    if url.startswith(base):return r.continue_()
    if url.startswith('https://raw.githubusercontent.com/Achi1984/meridian/v12-data/output/report.json'):
        hits.append(r.request.headers.get('authorization'))
        return r.fulfill(json=report,headers={'Access-Control-Allow-Origin':'*'})
    if '.code.run/api/private/portfolio-history' in url:
        return r.fulfill(json={'points':[]},headers={'Access-Control-Allow-Origin':'*'})
    return r.fulfill(status=503,json={},headers={'Access-Control-Allow-Origin':'*'})
with sync_playwright() as p:
    browser=p.chromium.launch()
    for w in [390,320,430,1280]:
        page=browser.new_page(viewport={'width':w,'height':844},is_mobile=w<600,locale='de-AT')
        page.set_default_timeout(6000)
        page.route('**/*',route)
        errors=[];hits.clear()
        page.on('pageerror',lambda e: errors.append(str(e)))
        try:
            page.goto(base+'dashboard/')
            assert page.locator('#app').is_hidden() and not hits
            page.screenshot(path=out/f'{w}-login.png')
            page.fill('#app-access-password','screenshot-test')
            page.press('#app-access-password','Enter')
            page.wait_for_selector('#market-pulse .counts')
            assert page.locator('#market126').is_visible(), ('missing market link',w)
            assert page.locator('#market126').get_attribute('href').endswith('/v12-market126/Dashboard.md')
            assert hits and not any(hits)
            page.screenshot(path=out/f'{w}-home.png')
            page.click('#market-pulse')
            page.wait_for_selector('#results tbody tr')
            page.select_option('#phase','quant')
            assert page.locator('#results tbody tr').count()==sum(x['phase']=='quant' for x in report['research']['rows'])
            page.screenshot(path=out/f'{w}-lab.png')
            for name in ['depot','bots','strategies','command','lab']:
                page.click('#nav [data-v="'+name+'"]')
                assert page.locator('#view-'+name).is_visible()
                assert page.locator('#app-main>.view:visible').count()==1
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),(name,w)
                page.screenshot(path=out/f'{w}-{name}.png')
                if w<600 and name=='bots':
                    page.locator('#view-bots .quick-links button:visible').first.click()
                    page.click('#nav [data-v="bots"]')
                    assert page.evaluate('scrollY<2')
                page.keyboard.press('End')
                page.wait_for_function('window.innerHeight+window.scrollY >= document.documentElement.scrollHeight-2')
            assert page.locator('#phase').input_value()=='quant'
            assert page.evaluate('''Array.from(document.querySelectorAll("#nav button span:last-child")).every(s=>s.offsetHeight<=parseFloat(getComputedStyle(s).lineHeight)+2)'''),w
            assert page.url==base+'dashboard/'
            page.click('#app-access-lock')
            assert page.locator('#app').is_hidden() and page.locator('#app-access-gate').is_visible()
            assert not errors,errors
            print('PASS',w,flush=True)
        finally:
            print(errors,'report requests',len(hits),page.locator('#market-stamp').text_content(),flush=True)
            page.screenshot(path=out/f'{w}-end.png')
            page.close()
    browser.close()
http.shutdown()

import subprocess, sys
subprocess.run([sys.executable,"dashboard/check_algo.py"],check=True)
