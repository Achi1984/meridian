"""Twelve-month study, fixed universe and monthly past-only selection."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
from panel102 import START,TEST,END,BAR,CORE,stamp
from sim102 import THRESHOLDS,EXECUTIONS,preprocess,simulate

FIRST=(TEST-START)//BAR
LAST=(END-START)//BAR
MARCH=(stamp(2026,3)-START)//BAR
JUNE=(stamp(2026,6)-START)//BAR


def load(folder):
    meta=json.loads((folder/'manifest.json').read_text())
    if (meta['start'],meta['test_start'],meta['end_exclusive'])!=(START,TEST,END):
        raise ValueError('wrong calendar')
    data={}
    for c,m in meta['markets'].items():
        if not c.isalnum():
            raise ValueError('bad coin')
        raw=(folder/(c+'.json')).read_bytes()
        if sha256(raw).hexdigest()!=m['sha256']:
            raise ValueError('hash mismatch')
        item=json.loads(raw)
        item['rates']={int(t):r for t,r in item['rates'].items()}
        if len(item['bars'])!=LAST or item['bars'][0]['time']!=START:
            raise ValueError('calendar')
        data[c]=item
    if not set(CORE)<=data.keys():
        raise ValueError('missing core coin')
    return meta,preprocess(data)


def choose(prepared,start,end):
    scores=[]
    for c in sorted(prepared[0]):
        m=simulate(prepared,start,end,[c],None,'taker')
        if m['n']>=5:
            scores.append((m['stress'],c))
    return [c for score,c in sorted(scores,key=lambda a:(-a[0],a[1]))[:5]]


def rotations(prepared):
    changes={}
    for m in range(3,12):
        start=(stamp(2026,m)-START)//BAR
        previous=(stamp(2026,m-3)-START)//BAR if m>3 else FIRST
        changes[start]=choose(prepared,previous,start)
    return changes


def study(prepared,changes):
    all_coins=prepared[0].keys()
    for window,start,end in [('year',FIRST,LAST),('first',FIRST,JUNE),('second',JUNE,LAST),('march',MARCH,LAST)]:
        for group,coins in [('core',CORE),('broad',all_coins),('rotate',all_coins)]:
            if group=='rotate' and window!='march':
                continue
            for threshold in THRESHOLDS:
                for execution in EXECUTIONS:
                    metrics=simulate(prepared,start,end,coins,threshold,execution,
                                     changes if group=='rotate' else None)
                    yield dict(window=window,group=group,threshold=threshold or 'off',execution=execution,**metrics)


def report(meta,results,changes):
    lines=['# V12.98–102 · Zwölf Monate Reversal','',
           '**Im Jahreslauf verloren alle 15 Varianten der fünf bisherigen Coins.** Das neue OKX-Paperportfolio prüft die Regel mit 0,75 und Taker unabhängig. Die beste Maker-Variante im breiten Korb wurde rückblickend ausgewählt. [Einzelbeiträge und Stress](CONCENTRATION.md) zeigen ihre Abhängigkeit von wenigen Gewinnen. Die monatliche Auswahl blieb in allen 15 Rechnungen negativ.','',
           'Binance USD-M vom 01.12.2025 bis 30.11.2026 UTC. 5.000 USDT je unabhängiger Rechnung, höchstens 1.000 je Position, maximal fünf Coins gleichzeitig. Netto inklusive offener Positionen nach geschätztem Ausstieg. Stress verdoppelt Gebühren und Slippage bei gleichen Ausführungen. DD in Prozent. Beträge in USDT.','',
           f"Vollständige Kerzen für {len(meta['markets'])} Märkte. Die Top 50 stammen aus einer nachträglichen Rangliste vom 21.12.2026 mit Veraltungswarnung. Die Auswahl ist verzerrt. Keine historische Indexzusammensetzung. [Methoden](README.md) · [Alle Varianten](results.csv) · [Abdeckung](coverage.json)",'']
    for window,group,title in [('year','core','ALGO, ICP, ENA, LTC und ETC'),('year','broad','Verfügbare Top-50-Märkte'),('march','rotate','Monatliche Auswahl von März bis November')]:
        lines+=['## '+title,'','| Grenze | Einstieg | Orders | Fills | Netto | Stress | Max. DD | Ohne Top 3 |',
                '|---|---|---:|---:|---:|---:|---:|---:|']
        for r in results:
            if r['window']==window and r['group']==group:
                lines.append('| {threshold} | {execution} | {orders} | {fills} | {net:+.2f} | {stress:+.2f} | {dd:.2f} | {without3:+.2f} |'.format(**r))
        lines+=['']
    lines+=['## Zeitgleicher Vergleich März bis November bei 0,75','','| Gruppe | Einstieg | Netto | Stress | Max. DD |','|---|---|---:|---:|---:|']
    for r in results:
        if r['window']=='march' and r['threshold']==.75:
            lines.append('| {group} | {execution} | {net:+.2f} | {stress:+.2f} | {dd:.2f} |'.format(**r))
    lines+=['','## Monatliche Auswahl','','| Monat 2026 | Coins nach Rang |','|---|---|']
    for month,coins in enumerate(changes.values(),3):
        lines.append(f"| {month:02} | {', '.join(coins)} |")
    return '\n'.join(lines)+'\n'


def main(folder,out):
    meta,prepared=load(folder)
    changes=rotations(prepared)
    rows=list(study(prepared,changes))
    out.mkdir(exist_ok=True)
    with (out/'results.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(v,5) if type(v)==float else v for k,v in row.items()})
    for market in meta['markets'].values():
        market.pop('sources',None)
    (out/'coverage.json').write_text(json.dumps(meta,sort_keys=True,indent=2)+'\n')
    (out/'RESULTS.md').write_text(report(meta,rows,changes))


if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
