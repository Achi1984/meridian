"""Fixed notional study #2294. Do not mix periods, horizons or groups."""
import csv
import json
from pathlib import Path
from statistics import mean
from datetime import datetime,timezone

H=(15,60,240,1440)
GROUPS=('base','oi','book','funding','all3','flush')
PERIODS=('2023-24','2025-26')


def change(a,b):
    return int(a>b)-int(a<b)


def aligned(row,side):
    tags=['base']
    for k in ('oi','book','funding'):
        if row['funding_sign' if k=='funding' else k]==side:
            tags.append(k)
    if len(tags)==4:
        tags.append('all3')
    if side==-1 and row['liq']==1 and row['oi']==-1:
        tags.append('flush')
    return tags


def settle(r,h):
    entry=r['t']+960
    end=entry+60*h
    if r['missing'] is not None and r['missing']<=16+h:
        return None
    rates=r['funding']
    if not rates or rates[0][0]>entry or rates[-1][0]<=end:
        return None
    cash=0
    for a,b in zip(rates,rates[1:]):
        if a[0]>end:
            break
        if abs(b[0]-a[0]-b[1]*3600)>2:
            return None
        if entry<b[0]<=end:
            if b[3] is None:
                return None
            cash+=b[2]*b[3]
    return cash


def trade(r,h,side):
    total=settle(r,h)
    if total is None:
        return None
    sign=side*change(r['change'],0)
    entry,exit_price=r['px'][1],r['px'][2+H.index(h)]
    units=1000/entry
    gross=sign*units*(exit_price-entry)
    cost=(1000+units*exit_price)*.001
    funding=-sign*total*units
    return dict(direction=sign,gross=gross,cost=cost,funding_paid=-funding,
                net=gross+funding-cost,stress=gross+funding-cost*2)


def nonoverlap(rows,h):
    free=0
    for r in rows:
        if r['t']>=free:
            yield r
            free=r['t']+60*h


def stats(rows):
    n=len(rows)
    longs=sum(r['direction']==1 for r in rows)
    def avg(field,trim=0):
        xs=sorted(r[field] for r in rows)
        return mean(xs[:n-trim]) if n>trim else ''
    equity=peak=dd=0
    for r in rows:
        equity+=r['net']
        peak=max(peak,equity)
        dd=max(dd,peak-equity)
    return dict(n=n,long=longs,short=n-longs,net=avg('net'),total=equity if n else '',
                dd=dd if n else '',double=avg('stress'),ex5=avg('net',5),
                double_ex5=avg('stress',5))


def write(name,rows):
    with open(name+'.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k:f'{v:.8f}' if isinstance(v,float) else v for k,v in row.items()})


def run():
    ledger=[]
    seen=set()
    for path in sorted(Path('.').glob('sample*.jsonl')):
        for line in path.read_text().splitlines():
            r=json.loads(line)
            key=r['coin'],r['day']
            if key in seen or abs(r['change'])<.003:
                raise ValueError(key)
            seen.add(key)
            for h in H:
                for side in (1,-1):
                    result=trade(r,h,side)
                    if result:
                        ledger.append(dict(day=r['day'],t=r['t'],period=PERIODS[int(r['day']>='2025')],
                            coin=r['coin'],news=r['news'],minutes=h,side=side,
                            groups='|'.join(aligned(r,side)),**result))
    ledger.sort(key=lambda r:r['t'])
    write('ledger',ledger)
    opposite={(r['coin'],r['day'],r['minutes'],-r['side']):r for r in ledger}
    pairs=[]
    summary=[]
    for coin in ('ETHUSDT','BTCUSDT'):
        for news in ('any','release','other'):
            for h in H:
                for side in (1,-1):
                    for period in PERIODS:
                        sample=[r for r in ledger if r['coin']==coin and r['period']==period and
                                r['minutes']==h and r['side']==side and news in ('any',r['news'])]
                        for group in GROUPS:
                            if group=='flush' and side==1:
                                continue
                            selected=list(nonoverlap([r for r in sample if group in r['groups'].split('|')],h))
                            m=stats(selected)
                            reverse=stats([opposite[c['coin'],c['day'],h,side] for c in selected])
                            pairs.append(dict(coin=coin,news=news,minutes=h,side=side,period=period,
                                group=group,n=m['n'],rule=m['net'],opposite=reverse['net'],
                                rule_stress_trim=m['double_ex5'],opposite_stress_trim=reverse['double_ex5']))
                            if group=='base':
                                base=m['net']
                            passed=min(m['long'],m['short'])>=10 and m['double_ex5']>0 and (group=='base' or m['net']>base)
                            summary.append(dict(coin=coin,news=news,minutes=h,side=side,period=period,
                                                group=group,**m,passed=int(passed)))
    write('pairs',pairs)
    write('summary',summary)
    write('primary',[r for r in summary if r['news']=='any' and r['minutes']==240])


if __name__=='__main__':
    run()
