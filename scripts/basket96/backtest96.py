"""Reproducible, separately capitalized portfolio tests, one exchange per panel."""
from hashlib import sha256
import csv
import json
from pathlib import Path
import sys
import zipfile

from engine96 import MARKETS, MODES, MINUTES, seed, advance
from archive96 import TEST, START, END, BAR, stamp
from study import ARCHIVE, validate


def read(path):
    b,r={},{}
    if path.is_file():
        if sha256(path.read_bytes()).hexdigest()!=ARCHIVE:
            raise ValueError('OKX archive mismatch')
        with zipfile.ZipFile(path) as z:
            for c in MARKETS:
                a=json.loads(z.read('archive/output/history.json' if c=='BTC' else 'alt-results/'+c+'.json'))
                b[c]=a['bars']
                r[c]={int(k):v for k,v in a['rates'].items()}
                validate(b[c],r[c])
        return b,r,[('OKX 22.10.–20.12. inkl. Vorlauf',100,len(b['BTC']))],{}
    manifest=json.loads((path/'manifest.json').read_text())
    for c in MARKETS:
        raw=(path/(c+'.json')).read_bytes()
        if sha256(raw).hexdigest()!=manifest['markets'][c]['sha256']:
            raise ValueError('panel mismatch')
        a=json.loads(raw)
        b[c]=a['bars']
        r[c]={int(k):v for k,v in a['rates'].items()}
        if b[c][0]['time']!=START or b[c][-1]['time']!=END-BAR:
            raise ValueError('panel time range')
    i,j,k=[(t-START)//BAR for t in (TEST,stamp(9),END)]
    return b,r,[('Juni–November',i,k),('Juni–August',i,j),('September–November',j,k)],{c:manifest['markets'][c]['excluded'] for c in MARKETS}


def compare(b,r,windows,excluded):
    for name,i,j in windows:
        panel={c:v[:j] for c,v in b.items()}
        rates={c:{t:x for t,x in v.items() if t<panel[c][-1]['time']+BAR} for c,v in r.items()}
        batch=[]
        for minutes in MINUTES:
            for mode in MODES:
                s,events=advance(seed(b['BTC'][i]['time'],mode,minutes),panel,rates,excluded)
                closed=[x for x in events if x['action']=='exit']
                if len(closed)!=s['closed'] or abs(sum(x['net'] for x in closed)-s['net'])>1e-6:
                    raise ValueError('trade reconciliation')
                winners=sorted((x['net'] for x in closed if x['net']>0),reverse=True)
                batch.append(dict(window=name,minutes=minutes,mode=mode,n=s['closed'],
                       excluded=sum(x.get('reason')=='unknown funding' for x in events),
                       open=len(s['positions']),blocked=s['blocked'],net=s['equity']-5000,
                       stress=s['equity_stress']-5000,dd=s['max_dd'],realized=s['net'],
                       fees_slip=s['equity_cost'],funding=s['funding']+sum(p['funding'] for p in s['positions'].values()),
                       without3=s['equity']-5000-sum(winners[:3])))
        yield from sorted(batch,key=lambda x:-x['net'])


def report(path,out):
    inputs=read(path)
    data=list(compare(*inputs))
    out.mkdir(exist_ok=True)
    with (out/'results.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n')
        writer.writeheader()
        for row in data:
            writer.writerow({k:round(v,5) if type(v)==float else v for k,v in row.items()})
    title='OKX · Kontrollrechnung' if path.is_file() else 'Binance USD-M · 01.06.–30.11.2026 UTC'
    lines=['# V12.95 · '+title,'',
           'Je Regel und Zeitraum ein eigenes Startkapital von 5.000 USDT. Netto enthält offene Positionen zum letzten Schlusskurs abzüglich geschätzter Ausstiegskosten. Handelskosten 0,07 % pro Seite inklusive Slippage. Funding zu historischen Raten mit Eröffnungskurs als Näherung. Stress verdoppelt Handelskosten bei denselben Ausführungen. DD ist der maximale Rückgang auf Viertelstundenbasis. Ohne 3 zieht bis zu drei größte abgeschlossene Gewinner ohne Neuverteilung ab. Die Teilzeiträume starten jeweils leer.','',
           'fixed bis 1.000 USDT je Coin, adaptive nach relativem Volumen, btc mit BTC-Sperre, corr mit Korrelationssperre, combined kombiniert die drei Anpassungen. Alle Ergebnisse sind historisch.']
    if any(inputs[-1].values()):
        lines+=['','ENA fehlt am 24.06.2026 um 04 Uhr UTC eine Fundingrate. Einstiege, die diesen Zeitpunkt überspannen würden, bleiben in der jeweiligen Simulation gesperrt. Die CSV zählt sie unter excluded. Keine Ersetzung durch null.']
    previous=None
    for row in data:
        if previous!=row['window']:
            previous=row['window']
            lines+=['','## '+previous,'','| Min. | Regel | Geschlossen | Offen | Netto | Stress | Max. DD % | Ohne 3 |',
                    '|---:|---|---:|---:|---:|---:|---:|---:|']
        lines.append('| {minutes} | {mode} | {n} | {open} | {net:+.2f} | {stress:+.2f} | {dd:.2f} | {without3:+.2f} |'.format(**row))
    text='\n'.join(lines)+'\n'
    (out/'RESULTS.md').write_text(text)
    print(text)


if __name__=='__main__':
    report(Path(sys.argv[1]),Path(sys.argv[2]))
