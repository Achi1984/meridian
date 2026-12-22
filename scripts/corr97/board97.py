"""Append a separate, read-only status for the V12.97 portfolio."""
import os
from pathlib import Path
import time
from dashboard import local
from launch97 import START,check
from ranking96 import ranking
from watch import fetch,verdict


def render(root,now,get=None):
    if get is None:
        deadline=time.monotonic()+240
        def get(endpoint):
            return fetch(endpoint,deadline)
    page,alerts=ranking(root,now,get)
    lines=['## [V12.97 · Korrelationsportfolio](https://github.com/Achi1984/meridian/blob/v12-corr-5000/state.json)','']
    warning=None
    try:
        s=get('contents/state.json?ref=v12-corr-5000')
        check(s)
        t=s['observed_until']
        if type(t)!=int or t%900000 or t>now or s['next']!=max(t,START):
            raise ValueError('bad timestamp')
        runs=get('actions/workflows/corr-5000.yml/runs?branch=main&event=schedule&status=completed&per_page=2')
        status,alarm=verdict([r['conclusion'] for r in runs['workflow_runs']])
        if alarm or now-t>3600000:
            warning='Korrelationsportfolio · Planläufe oder Datenstand prüfen'
        lines.extend([f"{local(t)} · {status} · Start 5.000 USDT · Equity {s['equity']:.2f} · frei {s['cash']:.2f}",
                      '',f"Realisiert {s['net']:+.2f} USDT · Stress inkl. offen {s['equity_stress']-5000:+.2f} · max. DD {s['max_dd']:.2f} % · {s['closed']} Abschlüsse · offen {', '.join(sorted(s['positions'])) or '–'}",
                      '', 'Eigene Buchführung ab 21.12.2026 um 16:45 Wien. Vergleich mit V12.92 nur über gemeinsame Zeiträume.'])
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError):
        warning='Korrelationsportfolio · Daten ungeprüft'
        lines.append('Daten ungeprüft.')
    if warning:
        alerts.append(warning)
        page='**'+warning+'**\n\n'+page
    if '## V12.96 ·' not in page:
        page+='\n\n'+'\n'.join(lines)+'\n'
    else:
        page=page.replace('## V12.96 ·','\n'.join(lines)+'\n\n## V12.96 ·')
    (root/'board/Dashboard.md').write_text(page)
    return page,alerts


if __name__=='__main__':
    page,alerts=render(Path('.'),int(time.time()*1000))
    with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:
        f.write(page)
    with open(os.environ['GITHUB_OUTPUT'],'a') as f:
        f.write('alarm='+str(bool(alerts)).lower()+'\n')
    for alert in alerts:
        print('::warning::'+alert)
    print(page)
