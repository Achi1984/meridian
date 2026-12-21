"""Read-only supervision of Reversal ledgers. Only the dashboard publisher can write."""
from pathlib import Path
import json
import os
import subprocess
import time

import dashboard

EXTRA = {'ena-240': ('V12.73',240,1797846300000),
         'etc-240': ('V12.74',240,1797846300000),
         'ltc-240': ('V12.74',240,1797846300000),
         'ena-480': ('V12.85',480,1797856200000),
         'ltc-480': ('V12.86',480,1797856200000),
         'icp-480': ('V12.87',480,1797856200000),
         'etc-480': ('V12.87',480,1797856200000)}
ACCOUNTS = {**dashboard.BOTS, **EXTRA}
FORWARD = {'etc-240','ltc-240','icp-480','etc-480'}


def fetch(endpoint, deadline=None):
    if deadline is None:
        deadline = time.monotonic()+60
    headers = ['-H', 'Accept: application/vnd.github.raw+json'] if endpoint.startswith('contents/') else []
    repo = os.environ['GITHUB_REPOSITORY']
    for delay in (0,1,3):
        if time.monotonic()+delay >= deadline:
            break
        time.sleep(delay)
        remaining = deadline-time.monotonic()
        if remaining <= 0:
            break
        try:
            return json.loads(subprocess.check_output(
                ['gh','api',*headers,'repos/'+repo+'/'+endpoint], timeout=min(15,remaining)))
        except (subprocess.SubprocessError, ValueError):
            continue
    raise ValueError('GitHub API')


def collect(root, get=None):
    if get is None:
        deadline = time.monotonic()+240
        def get(endpoint):
            return fetch(endpoint,deadline)
    checks = {}
    for name in ACCOUNTS:
        path = root/'ledgers'/name/'state.json'
        path.parent.mkdir(parents=True,exist_ok=True)
        path.unlink(missing_ok=True)
        try:
            raw = get('contents/state.json?ref=v12-'+name)
            path.write_text(json.dumps(raw,allow_nan=False))
        except (ValueError,TypeError,KeyError):
            pass
        try:
            data = get('actions/workflows/'+name+'.yml/runs?branch=main&event=schedule&status=completed&per_page=2')
            runs = data['workflow_runs']
            checks[name] = [r['conclusion'] for r in runs]
        except (ValueError,TypeError,KeyError):
            checks[name] = None
    return checks


def verdict(results):
    if results is None:
        return 'Laufstatus unbekannt', True
    if not results:
        return 'Noch kein Planlauf', False
    if results[0]=='success':
        return ('Wieder aktiv' if results[1:] and results[1]!='success' else 'OK'), False
    if len(results)>1 and results[1]!='success':
        return 'Zwei Planläufe ohne Erfolg', True
    return 'Letzter Planlauf ohne Erfolg', False


def render(root, now, checks):
    # Reuse the six-account validator and drawdown history in this process only.
    old_bots, old_measure = dashboard.BOTS, dashboard.measure
    states = {}

    def checked(name,state,previous,at):
        if name in EXTRA and state.get('role') != ('forward' if name in FORWARD else 'paper'):
            raise ValueError('account role')
        record,cells = old_measure(name,state,previous,at)
        states[name] = cells[0]
        return record,cells

    try:
        dashboard.BOTS, dashboard.measure = ACCOUNTS, checked
        page = dashboard.build(root,now)
    finally:
        dashboard.BOTS, dashboard.measure = old_bots, old_measure

    alerts = []
    summary = ['## Automatische Überwachung', '',
               '| Konto | Typ | Letzter abgeschlossener Planlauf |',
               '|---|---|---|']
    for name in ACCOUNTS:
        status,alarm = verdict(checks.get(name))
        data = states.get(name,'Daten fehlen oder sind ungültig')
        if alarm or data not in ('aktuell','Vorlauf'):
            alerts.append(f'{name} · {data} · {status}')
        kind = 'Vorwärtstest' if name in FORWARD else 'Paperbot'
        url = 'https://github.com/Achi1984/meridian/actions/workflows/'+name+'.yml'
        summary.append(f'| [{name}]({url}) | {kind} | {status} |')
    headline = ('**Prüfung erforderlich**\n\n'+'\n'.join('- '+a for a in alerts) if alerts
                else f'**Alle {len(ACCOUNTS)} Datenstände geprüft. Keine Alarmschwelle erreicht.**')
    page = page.replace('# Meridian · Reversal-Paperkonten',
                        f'# Meridian · Reversal · {len(ACCOUNTS)-len(FORWARD)} Paperbots und {len(FORWARD)} Vorwärtstests\n\n'+headline)
    page += '\n'+'\n'.join(summary)+'\n\nDie Laufanzeige umfasst auch Nebenjobs. Der nächste reguläre Lauf setzt beim letzten gespeicherten Stand fort. Nach zwei erfolglosen Planläufen, unprüfbaren oder über 60 Minuten alten Daten löst die Überwachung Alarm aus. [Fehlerbehebung](https://github.com/Achi1984/meridian/blob/main/scripts/monitor84/README.md)\n'
    (root/'board'/'Dashboard.md').write_text(page)
    return page,alerts


if __name__=='__main__':
    root = Path('.')
    checks = collect(root)
    page,alerts = render(root,int(time.time()*1000),checks)
    with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:
        f.write(page)
    with open(os.environ['GITHUB_OUTPUT'],'a') as f:
        f.write('alarm='+str(bool(alerts)).lower()+'\n')
    for alert in alerts:
        print('::warning::'+alert)
    print(page)
