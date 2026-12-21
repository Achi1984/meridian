"""V12.153 independent BTC/ICP/ETC paper cohort. Only reads V12.150 receipts."""
from datetime import datetime, timezone
from pathlib import Path
import gzip
import hashlib
import json
import math
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from lab150 import short

HOUR=short.HOUR
SPAN=30*24*HOUR
COINS=('BTC','ICP','ETC')
FIELDS=('net','realized','stress','fees','slippage','funding')


def check(ok):
    if not ok:
        raise ValueError('inconsistent Short data')


def pin(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def prefix(panel,end):
    return pin({c:[panel[c]['step'], [b for b in panel[c]['bars'] if b['time']<end],
                   {k:v for k,v in panel[c]['rates'].items() if int(k)<end}] for c in COINS})


def replay(panel,start,end):
    rows={}
    for c in COINS:
        p=panel[c]
        result=short.replay(p['bars'],{int(k):v for k,v in p['rates'].items()},start,end)
        rows[c]={}
        for mode,account in result.items():
            rows[c][mode]={k:account[k]/3 for k in FIELDS}
            rows[c][mode].update(closed=account['closed'],open=account['open'],dd=account['dd'])
    totals={}
    for mode in short.MODES:
        t={k:math.fsum(rows[c][mode][k] for c in COINS) for k in FIELDS}
        t.update(equity=1000+t['net'],closed=sum(rows[c][mode]['closed'] for c in COINS),
                 open=sum(rows[c][mode]['open'] for c in COINS))
        totals[mode]=t
    return dict(start=start,end=end,markets=rows,totals=totals)


def evaluate(report,raw,prior,now):
    check(report['version']=='V12.150' and hashlib.sha256(raw).hexdigest()==report['archive_sha256'])
    end=report['end']
    check(type(end) is int and end%HOUR==0 and end<=report['observed']<=now and now-end<3*HOUR)
    panel=json.loads(raw)
    for c in COINS:
        p=panel[c]
        check(c not in report['gaps'] and p['coin']==c and p['end']==end)
        first=p['bars'][0]['time']
        check(first%HOUR==0 and [b['time'] for b in p['bars']]==list(range(first,end,short.BAR)))
        check(p['step'] in (1,2,4,8))
        check(set(p['rates'])=={str(t) for t in range(first,end,p['step']*HOUR)})
    if prior:
        check(prior['version']=='V12.153' and prior['last']<=end and
              prior['origin']==pin([prior['created'],prior['launch'],prior['history']]) and
              prior['launch']==(prior['created']//HOUR+1)*HOUR and
              prior['prefix']==prefix(panel,prior['last']))
        created,launch,history=prior['created'],prior['launch'],prior['history']
    else:
        created,launch=now,(now//HOUR+1)*HOUR
        history=replay(panel,end-SPAN,end)
    forward=replay(panel,launch,end) if end>launch else None
    return dict(version='V12.153',created=created,launch=launch,last=end,initial=1000,
                archive_sha256=report['archive_sha256'],prefix=prefix(panel,end),
                origin=pin([created,launch,history]),history=history,forward=forward,
                status='observing' if forward else 'waiting')


def run(now_ms):
    checkpoint=Path('ledger/trio.json')
    prior=json.loads(checkpoint.read_bytes()) if checkpoint.exists() else None
    try:
        report=json.loads(Path('source/report.json').read_bytes())
        raw=gzip.decompress(Path('source/candles.json.gz').read_bytes())
        d=evaluate(report,raw,prior,now_ms)
    except (ValueError,TypeError,KeyError,OSError,ArithmeticError,IndexError,EOFError) as err:
        if prior is None:
            raise
        # Keep the last confirmed archive prefix and launch. No current PnL.
        d=dict(prior,status='gap',forward=None,issue=type(err).__name__)
    path=Path('result/trio.json')
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(d,allow_nan=False,indent=2)+'\n')
    return d


def stamp(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).strftime('%d.%m.%Y %H:%M UTC')


def render(d):
    lines=['## V12.153 · Short-Portfolio', '',
           f"Start {stamp(d['launch'])} · Daten bis {stamp(d['last'])} · 1.000 USDT, drei gleiche Startanteile.",
           '', 'Compound riskiert 0,5 % des jeweiligen Kontostands, der Vergleich einen festen Betrag '
           'von 5/3 USDT je Markt. Beide rechnen mit je 5 bp Gebühr und 3 bp Slippage pro Seite, '
           'einschließlich Ausstiegsreserve. Positives Funding ist eine Gutschrift. '
           'Stress verdoppelt Gebühren und Slippage bei gleicher Menge.', '']
    for group,label in [('forward','Vorwärtslauf'),('history','Historische 30 Tage')]:
        window=d[group]
        if not window:
            lines+=['Datenlücke · Bewertung ausgesetzt.' if d['status']=='gap' else
                    'Der erste volle Stundenabschluss nach Start steht aus.','']
            continue
        lines+=[f"### {label} · {stamp(window['start'])} bis {stamp(window['end'])}",'',
                '| Markt | Modell | Zu | Offen | Netto | Stress | Kosten | Funding |',
                '|---|---|---:|---:|---:|---:|---:|---:|']
        for c,arms in [*window['markets'].items(),('Gesamt',window['totals'])]:
            for mode,r in arms.items():
                lines.append(f"| {c} | {mode} | {r['closed']} | {r['open']} | {r['net']:+.2f} | "
                             f"{r['stress']:+.2f} | {r['fees']+r['slippage']:.2f} | {r['funding']:+.2f} |")
        lines.append('')
    return '\n'.join(lines)
