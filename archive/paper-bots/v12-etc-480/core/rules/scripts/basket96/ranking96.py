"""Read-only dashboard extension. Preserve previous ledger history."""
import json
import os
from pathlib import Path
import time

import watch
from dashboard import local
from run96 import START,check


def ranking(root,now,fetch=None):
    if fetch is None:
        deadline=time.monotonic()+240
        def fetch(endpoint):
            return watch.fetch(endpoint,deadline)
    old,forward=watch.ACCOUNTS,watch.FORWARD
    watch.ACCOUNTS={**old,'algo-480':('V12.91',480,START)}
    watch.FORWARD=forward|{'algo-480'}
    try:
        # ALGO is the only additional single-market account.
        watch.EXTRA['algo-480']=watch.ACCOUNTS['algo-480']
        checks=watch.collect(root,fetch)
        page,alerts=watch.render(root,now,checks)
    finally:
        watch.ACCOUNTS,watch.FORWARD=old,forward
        watch.EXTRA.pop('algo-480',None)
    history=json.loads((root/'board/history.json').read_text())
    lines=['## V12.96 · Rang nach realisiertem Netto','',
           'Nur aktuelle Einzelkonten mit Abschlüssen. Bei unterschiedlichen Startzeiten sind die Beträge eingeschränkt vergleichbar.']
    eligible=[(k,v) for k,v in history.items() if v['closed'] and now-v['last']<=3600000
              and f'/v12-{k}/state.json) | aktuell |' in page]
    for i,(name,data) in enumerate(sorted(eligible,key=lambda x:(-x[1]['net'],x[0])),1):
        lines.append(f"{i}. {name} · {data['net']:+.2f} USDT · {data['closed']} Abschlüsse")
    if not eligible:
        lines+=['','Noch keine wertbaren Abschlüsse.']
    portfolio=['## [V12.92 · Gemeinsames Paperportfolio](https://github.com/Achi1984/meridian/blob/v12-portfolio-5000/state.json)','']
    try:
        s=fetch('contents/state.json?ref=v12-portfolio-5000')
        check(s)
        t=s['observed_until']
        if type(t)!=int or t%900000 or t>now or s['next']!=max(t,START):
            raise ValueError('timestamp')
        runs=fetch('actions/workflows/portfolio-5000.yml/runs?branch=main&event=schedule&status=completed&per_page=2')
        status,alarm=watch.verdict([r['conclusion'] for r in runs['workflow_runs']])
        if alarm or now-t>3600000:
            alerts.append('Portfolio · Planläufe oder Datenstand prüfen')
        portfolio+=[f"{local(t)} · {status} · Start 5.000 USDT · Equity {s['equity']:.2f} · frei {s['cash']:.2f} · realisiert {s['net']:+.2f} · max. DD {s['max_dd']:.2f} % · {s['closed']} Abschlüsse · offen {', '.join(sorted(s['positions'])) or '–'}"]
        for mode,alt in sorted(s.get('comparisons',{}).items()):
            if 'error' in alt:
                alerts.append('Portfolio · Vergleich ungeprüft')
                continue
            portfolio.append(f"- {mode} · Netto inkl. offen {alt['equity']-5000:+.2f} USDT · DD {alt['max_dd']:.2f} %")
        portfolio.insert(2,'')
        portfolio.insert(3,'Vergleichsrechnungen ohne zusätzliches Kapital')
        portfolio.insert(4,'')
    except (TypeError,KeyError,AttributeError,ValueError,OverflowError):
        alerts.append('Portfolio · Daten ungeprüft')
        portfolio+=['Daten ungeprüft.']
    if alerts and alerts[-1].startswith('Portfolio ·'):
        page='**'+alerts[-1]+'**\n\n'+page
    page=page.replace('## Automatische Überwachung','\n'.join(portfolio+['']+lines+['','## Automatische Überwachung']))
    (root/'board/Dashboard.md').write_text(page)
    return page,alerts


if __name__=='__main__':
    page,alerts=ranking(Path('.'),int(time.time()*1000))
    with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:
        f.write(page)
    with open(os.environ['GITHUB_OUTPUT'],'a') as f:
        f.write('alarm='+str(bool(alerts)).lower()+'\n')
    for alert in alerts:
        print('::warning::'+alert)
    print(page)
