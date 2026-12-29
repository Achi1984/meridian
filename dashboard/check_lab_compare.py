"""Offline DOM test of the actual generated lab, using synthetic reports only."""
from os import environ
from pathlib import Path
from playwright.sync_api import sync_playwright

html = Path(__file__).with_name('index.html').read_text()
template, script = html.split('<template id="lab-content">')[1].split('</template>\n<script type="module">')
lab = script.split("'use strict';", 1)[1].split('</script>')[0]
fixture = """<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{background:#0a111c;margin:12px}</style>
<div id="app" hidden></div><div id="lab-root"></div>
<div id="market-pulse"><small></small><div class="counts"><span id="fresh-count"></span><span id="stale-count"></span></div><div class="bar"><i></i></div></div>
<template id="lab-content">""" + template + """</template>
<script>
const app=document.getElementById('app'),pulse=document.getElementById('market-pulse');
const shadow=document.getElementById('lab-root').attachShadow({mode:'open'});
shadow.append(document.getElementById('lab-content').content.cloneNode(true));
const access={isUnlocked:()=>false,subscribe:fn=>window.lockLab=()=>fn({status:'locked'})};
""" + lab + """
window.reportRows=items=>render({as_of:'2026-12-20T13:00:00Z',scanner:{ranked:1,fresh:1,stale:0},research:{rows:items}});
</script>"""
rows = [dict(variant='LS15', phase=phase, trades=0, net=n, drawdown=0.1, status='Test')
        for phase,n in [('holdout',0),('train',10),('train_stress',-2),('forward',None)]]
rows += [dict(variant='LS150',phase='holdout',net=50),
         dict(variant='<img src=x onerror=alert(1)>',phase='holdout',net=-10)]
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=environ.get('CHROMIUM_PATH'))
    for width in (320,390,430,1280):
        page=browser.new_page(viewport={'width':width,'height':844},locale='de-AT')
        page.set_default_timeout(2500)
        errors=[]
        page.on('pageerror',lambda error: errors.append(str(error)))
        page.route('**/*',lambda route: route.abort())
        page.set_content(fixture)
        page.evaluate('reportRows',rows)
        get=page.locator
        assert get('#results tbody tr').count()==3
        assert get('#results img').count()==0
        get('#variant-search').fill(' ls15 ')
        assert get('#results tbody tr').count()==2
        get('#sort').select_option('variant')
        get('.variant-open').first.click()
        assert get('#variant-title').inner_text()=='LS15'
        assert get('#variant-list article').count()==4
        assert get('#variant-list article .neg').count()==1
        assert get('#variant-list article').last.locator('span').inner_text()=='–'
        assert get('#variant-list article').nth(2).locator('span').inner_text()=='0,00 USDT'
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
        page.evaluate('reportRows',rows+[rows[0]])
        assert get('#variant-list .duplicate').count()==2
        page.evaluate('reportRows',rows[4:])
        assert 'nicht mehr' in get('#variant-list').inner_text()
        get('#variant-close').click()
        assert get('#variant-comparison').is_hidden()
        page.evaluate('reportRows',rows)
        get('#variant-search').fill('kein Treffer')
        assert get('#results').is_hidden() and '0 von 3' in get('#summary').inner_text()
        get('#variant-clear').click()
        assert get('#results tbody tr').count()==3
        get('#phase').select_option('train')
        get('#variant-search').fill('LS15')
        get('.variant-open').click()
        page.evaluate('lockLab()')
        assert get('#variant-search').input_value()=='' and get('#variant-comparison').is_hidden()
        assert not get('#variant-list').inner_text() and not get('#variant-title').inner_text()
        assert not errors,errors
        print('PASS',width)
        page.close()
    browser.close()
