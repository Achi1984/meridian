"""Offline smoke tests. Synthetic trades only, including after the lock date."""
from pathlib import Path
import json, os
from status.main import summary
from playwright.sync_api import sync_playwright

script=Path(__file__).with_name('algo.js').read_text()
now=1798314365271
accounts={n:dict(cash=1000+i,trades=[dict(signal=1,net=i)],position=None)
          for i,n in enumerate(['Control','OI','Adaptive'])}
accounts['Control']['trades'].append(dict(signal=2,net=7))
accounts['Control']['cash']+=7
accounts['Adaptive']['position']=dict(qty=123,ask=.105,signal=now-300000,due=240)
sample=dict(schema='ALGO-199.1',market=dict(errors=[]),paused=False,last=now,accounts=accounts)
def project(sample):
    return summary(dict(active=True,ledger=chr(96)*3+'json\n'+json.dumps(sample)+'\n'+chr(96)*3))
sample['private']='omitted'
result=project(sample)
assert result['count']==1 and [r['net'] for r in result['rows']]==[0,1,2]
assert 'omitted' not in json.dumps(result) and 'trades' not in json.dumps(result)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('TEST_CHROME'))
    for width in [320,390,430,1280]:
        p=browser.new_page(viewport=dict(width=width,height=840))
        p.set_default_timeout(2500)
        hits=[]
        def intercept(route):
            hits.append(route.request)
            assert 'authorization' not in route.request.headers
            route.fulfill(status=503 if len(hits)==2 else 200,json=result,
                          headers={'Access-Control-Allow-Origin':'*'})
        p.route('**/*',intercept)
        p.set_content('<main id="app" hidden><div id="view-bots"><div id="algo-paper"></div></div></main>')
        p.add_script_tag(content="""let ms=1798314365271; Date.now=()=>ms;
        const app=document.querySelector('main'),access={isUnlocked:()=>!app.hidden,subscribe:fn=>window.onAccess=fn};
        """+script)
        assert not hits
        p.evaluate('app.hidden=false')
        p.wait_for_selector('article')
        assert p.locator('article').count()==3
        assert 'Vergleich netto 0,00' in p.locator('article').first.inner_text()
        assert '123 ALGO' in p.locator('article').last.inner_text()
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        p.evaluate('ms+=1200001')
        p.click('button')
        p.get_by_text('Abruf fehlgeschlagen · Veraltet',exact=False).wait_for()
        p.evaluate("app.hidden=true; onAccess({status:'locked'})")
        assert p.locator('article').count()==0
        p.evaluate('ms=1798758000000; app.hidden=false')
        p.get_by_text('2027 gesperrt').wait_for()
        assert len(hits)==2
        p.close()
        print('PASS ALGO',width)
    browser.close()
