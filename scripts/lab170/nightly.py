"""Non-trading rolling diagnostic. Live account state never enters the replay."""
import csv
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from hashlib import sha256
import json
from math import fsum,isclose
import os
from pathlib import Path
import sys
import time
from hunter import BAR,DAY,COINS,RULES,signals
from risk170 import exit_fill,drills
from filter170 import score

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'v12'))
from basket96 import archive96 as src
from transfer import _load

LABELS=dict(funding='Funding',flush='Gegenbewegung',volume='Volumenausbruch',
            relative='Relative Stärke',spread='Preisdifferenz')
COST=.0008


def date(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).strftime('%Y-%m-%d')


def reference(day):
    digest={}
    url=('https://data.binance.vision/data/futures/um/daily/klines/BTCUSDT/15m/'
         f'BTCUSDT-15m-{date(day)}.zip')
    bars=[src.candle(r) for r in src.rows(url,digest)]
    if [b['time'] for b in bars]!=list(range(day,day+DAY,BAR)):
        raise ValueError('incomplete BTC reference')
    return bars,digest


def panel(end):
    start=end-56*DAY
    data={}
    evidence={}
    def market(c):
        for attempt in range(2):
            try:
                bars,rates,tick,h=_load(c+'-USDT-SWAP',start,end)
                if any(b['volume']<=0 for b in bars):
                    raise ValueError('missing volume')
                return bars,rates,h
            except (OSError,ValueError):
                if attempt:
                    raise
                time.sleep(3)
    with ThreadPoolExecutor(3) as pool:
        tasks={c:pool.submit(market,c) for c in ('BTC','ETH','SOL')}
        ref=[]
        hashes={}
        with ThreadPoolExecutor(4) as archive:
            for rows,digest in archive.map(reference,range(start,end,DAY)):
                ref.extend(rows)
                hashes.update(digest)
        data['BINANCE']=(ref,{})
        evidence['BINANCE']=hashes
        for c,job in tasks.items():
            b,r,h=job.result()
            data[c]=(b,r)
            evidence[c]=dict(bars=len(b),settlements=len(r),hours=h,
                             sha256=sha256(json.dumps([b,r],sort_keys=True).encode()).hexdigest())
    return data,evidence


def simulate(coin,bars,rates,hits,start,end,allocation):
    # Fixed initial sizing capped by available equity, no reinvestment.
    trades=[]
    curve=[]
    pos=None
    realized=0.
    for b in bars:
        t=b['time']
        if not start<=t<end:
            continue
        if pos:
            pos['funding']-=pos['side']*pos['qty']*b['open']*rates.get(t,0.)
        elif t in hits and allocation+realized>0:
            s=hits[t]
            entry=b['open']
            pos=dict(coin=coin,side=s,at=t,entry=entry,qty=min(allocation*.25,allocation+realized)/entry,
                     stop=entry*(1-s*.015),funding=0.)
        unreal=0.
        if pos:
            price=exit_fill(pos['side'],pos['stop'],b)
            reason='stop' if price is not None else 'time' if t+BAR==pos['at']+16*BAR else 'boundary' if t+BAR==end else None
            if price is None:
                price=b['close']
            gross=pos['side']*pos['qty']*(price-pos['entry'])
            cost=COST*pos['qty']*(price+pos['entry'])
            unreal=gross+pos['funding']-cost
            if reason:
                trades.append(dict(**pos,bar=t,price=price,reason=reason,gross=gross,cost=cost,net=unreal))
                realized+=unreal
                unreal=0.
                pos=None
        curve.append(realized+unreal)
    if len(curve)*BAR!=end-start or pos:
        raise ValueError('incomplete simulation')
    return trades,curve


def trial(key,data,start,end):
    coins=COINS[key]
    trades=[]
    curves=[]
    count=0
    for coin in coins:
        hits=signals(key,coin,data,start,end)
        count+=len(hits)
        rows,marks=simulate(coin,*data[coin],hits,start,end,1000/len(coins))
        trades.extend(rows)
        curves.append(marks)
    equity=[fsum(v) for v in zip(*curves)]
    high=1000.
    dd=0.
    for x in equity:
        high=max(high,1000+x)
        dd=max(dd,100*(1-(1000+x)/high))
    closes=[0.]+equity[95::96]
    daily=[b-a for a,b in zip(closes,closes[1:])]
    sums={f:fsum(t[f] for t in trades) for f in ('net','cost','gross','funding')}
    net=sums['net']
    if not isclose(net,fsum(daily),abs_tol=1e-8) or not isclose(net,sums['gross']+sums['funding']-sums['cost'],abs_tol=1e-8):
        raise ValueError('inconsistent ledger')
    top=sorted((r['net'] for r in trades if r['net']>0),reverse=True)[:3]
    return dict(**sums,signals=count,trades=len(trades),dd=dd,daily=daily,
                stress=net-sums['cost'],without3=net-fsum(top)),trades


def study(data,end):
    tests=drills()
    if len(tests)!=7 or not all(tests.values()):
        raise ValueError('unsafe drill')
    journal=[]
    results={}
    for key in COINS:
        results[key]={}
        for name,cut in [('prior',end-24*DAY),('test',end)]:
            row,trades=trial(key,data,cut-24*DAY,cut)
            journal.extend(dict(rule=key,window=name,**t) for t in trades)
            results[key][name]=row
    checks=score({k:v['test']['daily'] for k,v in results.items()})
    for k,item in results.items():
        r=item['test']
        item['stats']=checks[k]
        item['qualified']=bool(checks[k]['passed'] and item['prior']['net']>0 and
                               r['trades']>=30 and min(r['stress'],r['without3'])>0)
    return dict(end=end,tests=tests,results=results,rules=RULES),journal


def render(doc):
    end=doc['end']
    rows=doc['results']
    passed=[LABELS[k] for k in rows if rows[k]['qualified']]
    lines=['# Meridian · Morgenbericht V12.170','',
           f"Auswertung {date(doc['created'])} UTC · Test {date(end-24*DAY)} bis {date(end)} exklusiv. "
           f"Vergleich ab {date(end-48*DAY)}. Je 24 Tage und 1.000 USDT, keine Übernahme von Gewinnen.",
           '', 'Weitere Prüfung · '+(', '.join(passed) or 'keine Variante qualifiziert')+'. Kein automatischer Start.',
           '', '| Hypothese | Vorher | Signale | Trades | Brutto | Kosten | Funding | Netto | Stress | Ohne 3 | DD % | p Holm |',
           '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for k,v in sorted(rows.items(),key=lambda x:-x[1]['test']['net']):
        r=v['test']
        lines.append(f"| {LABELS[k]} | {v['prior']['net']:+.2f} | {r['signals']} | {r['trades']} | "
                     f"{r['gross']:+.2f} | {r['cost']:.2f} | {r['funding']:+.2f} | {r['net']:+.2f} | "
                     f"{r['stress']:+.2f} | {r['without3']:+.2f} | {r['dd']:.2f} | {v['stats']['adjusted']:.4f} |")
    lines+=['','## Fünf feste Regeln','']
    for k,rule in RULES.items():
        lines.append(f"- **{LABELS[k]}** ({', '.join(COINS[k])}) · {rule}")
    lines+=['','OKX USDT-Swaps, gleiche Startanteile pro Markt. Einstieg nächste 15-Minuten-Eröffnung, '
            '25 % des jeweiligen Startanteils, höchstens verfügbares Kapital. Stopp 1,5 % mit Kurslücken, '
            'Ende nach vier Stunden oder am Fensterende. Ein Trade je Markt gleichzeitig. '
            'Je Seite 5 bp Gebühren und 3 bp Slippage als Modell, Funding mit historischen Sätzen zum Eröffnungskurs. '
            'Stress verdoppelt Gebühren und Slippage. Ohne 3 entfernt bis zu drei größte Nettogewinner bei gleichen Mengen.',
            '', 'Acht Dreitagesblöcke einschließlich Pausen. Einseitiger Vorzeichentest auf positive Blöcke '
            'unter angenommener Unabhängigkeit, Holm für fünf Regeln. Zusätzlich positiver Vorzeitraum, '
            'mindestens 30 Testtrades, positiver Stress und positiv ohne drei Gewinner. Nächtliche Fenster überlappen. '
            'Keine Korrektur über die Nächte. Historische Forschung, kein unabhängiger Vorwärtstest.',
            '', '## Isolierte Störungstests','', '7/7 bestanden · '+', '.join(doc['tests']),
            '', '[Daten und Prüfsummen](report.json) · [Simulierte Trades](journal.csv) · '
            f"[GitHub-Lauf](https://github.com/Achi1984/meridian/actions/runs/{doc['run']})",'']
    return '\n'.join(lines)


if __name__=='__main__':
    now=time.time_ns()//1000000
    end=(now//DAY-1)*DAY
    data,evidence=panel(end)
    doc,trades=study(data,end)
    doc.update(created=now,run=os.environ['GITHUB_RUN_ID'],sources=evidence,commit=os.environ['GITHUB_SHA'])
    out=Path('result')
    (out/'Dashboard.md').write_text(render(doc))
    (out/'report.json').write_text(json.dumps(doc,ensure_ascii=False,allow_nan=False,indent=2)+'\n')
    with (out/'journal.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames='rule window coin side at entry qty stop funding bar price reason gross cost net'.split())
        writer.writeheader()
        writer.writerows(sorted(trades,key=lambda x:x['at']))
    print('Net',[(k,round(v['test']['net'],2)) for k,v in doc['results'].items()])
