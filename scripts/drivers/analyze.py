"""Fixed protocol #2284. Returns in bp of entry notional, no compounding."""
import csv
from collections import defaultdict
from datetime import datetime
import json
from pathlib import Path
from statistics import fmean
from zoneinfo import ZoneInfo
import daily
import regimes

HERE=Path(__file__).parent
NY=ZoneInfo('America/New_York')
PERIODS=('2024','2025','2024-25','2026')


def read(name):
    with (HERE/name).open() as f:
        return list(csv.DictReader(f))


def write(name,rows):
    with open(name+'.csv','w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow({k:round(v,8) if isinstance(v,float) else v for k,v in r.items()})


def inputs():
    bars={}
    for path in Path('.').glob('NQ_1min_*.csv'):
        for r in csv.DictReader(path.open()):
            t=datetime.fromisoformat(r['datetime'])
            if t.tzinfo is None or t.utcoffset()!=t.astimezone(NY).utcoffset() or t.timestamp() in bars:
                raise ValueError('bad timestamp')
            bars[t.timestamp()]=float(r['open']),float(r['close']),float(r['volume'] or 0)
    days=[]
    for r in read('nq.csv'):
        x={k:v if k in ('day','market') else float(v) for k,v in r.items()}
        t=datetime.fromisoformat(x['day']+'T18:00').replace(tzinfo=NY).timestamp()
        assert abs((bars[t+840][1]/bars[t][0]-1)*10000-x['move'])<1e-7
        assert bars[t+960][0]==x['entry'] and bars[t+4560][0]==x['exit']
        x['strict']=all(bars[t+60*i][2]>0 for i in [-61,*range(77)])
        x['close']=bars[t-3660][1]
        days.append(x)
    return days


def funding(obs,marks):
    t,a,b,rates=obs
    if not a or not b or min(a,b)<=0:
        return None
    left=[r for r in rates if r[0]<=t]
    right=[r for r in rates if r[0]>t+3600]
    if not left or not right:
        return None
    inside=[r for r in rates if t<r[0]<=t+3600]
    chain=[left[-1],*inside,right[0]]
    if any(v[0]-u[0]!=3600*v[1] for u,v in zip(chain,chain[1:])):
        return None
    if any(not marks.get(str(k)) for k,_,_ in inside):
        return None
    return sum(rate*marks[str(k)]/a*10000 for k,_,rate in inside)


def build(days):
    perp=json.loads((HERE/'perps.json').read_text())
    marks=json.loads((HERE/'marks.json').read_text())
    filters=defaultdict(list)
    for r in daily.run(days)[0]:
        if r['strategy']=='continue':
            filters[r['day']].append(r['group']+'_'+r['filter'])
    ledger,coverage=[],[]
    for x in days:
        if abs(x['move'])<10:
            continue
        day=x['day']
        sign=1 if x['move']>0 else -1
        for market in ('NQ','BTCUSDT','ETHUSDT'):
            if market=='NQ':
                a,b=x['entry'],x['exit']
                fee=25*10000/(a*20)
                rate=0
                rules=['plain',*filters[day]]
            else:
                obs=perp[market][day]
                t,a,b,_=obs
                assert t==datetime.fromisoformat(day+'T18:16').replace(tzinfo=NY).timestamp()
                rate=funding(obs,marks[market])
                coverage.append(dict(day=day,market=market,valid=rate is not None,funding_long=rate))
                if rate is None:
                    continue
                fee=7*(1+b/a)
                rules=['plain']
            for side,direction in [(sign,'continue'),(-sign,'reverse')]:
                raw=side*(b/a-1)*10000
                for rule in rules:
                    ledger.append(dict(day=day,market=market,rule=rule,direction=direction,
                                       side=side,entry=a,exit=b,strict=x['strict'],gross=raw,
                                       cost=fee,funding_paid=side*rate,net=raw-fee-side*rate,
                                       stress=raw-2*fee-side*rate))
    return ledger,coverage


def stats(rows):
    out={'n':len(rows)}
    for side,key in ((1,'long'),(-1,'short')):
        v=[r['stress'] for r in rows if r['side']==side]
        out[key]=len(v)
        out[key+'_stress']=fmean(v) if v else None
    for field in ('net','stress'):
        v=sorted(r[field] for r in rows)
        out[field]=fmean(v) if v else None
        out[field+'_ex5']=fmean(v[:-5]) if len(v)>5 else None
    out['passed']=min(out['long'],out['short'])>=10 and min(out['long_stress'],out['short_stress'],out['stress_ex5'])>0
    return out


def summarize(ledger):
    output=[]
    rules=['plain']+[c+'_'+f for c in daily.GROUPS for f in daily.FILTERS]
    for strict in (False,True):
        for direction in ('continue','reverse'):
            for market in ('NQ','BTCUSDT','ETHUSDT'):
                data=[r for r in ledger if r['market']==market and r['direction']==direction
                      and (not strict or r['strict'])]
                for rule in rules if market=='NQ' else ['plain']:
                    group=[]
                    for period in PERIODS:
                        pool=[r for r in data if r['day'][:4]==period or
                              (period=='2024-25' and r['day'][:4]<'2026')]
                        selected=[r for r in pool if r['rule']==rule]
                        base=[r for r in pool if r['rule']=='plain']
                        delta=None
                        if market=='NQ' and base:
                            delta=(sum(r['net'] for r in selected)-sum(r['net'] for r in base))/len(base)
                        group.append(dict(strict=strict,market=market,rule=rule,direction=direction,
                                          period=period,**stats(selected),opportunities=len(base),
                                          delta_per_opportunity=delta))
                    for r in group:
                        r['both_pass']=group[-1]['passed'] and group[-2]['passed']
                    output.extend(group)
    return output


if __name__=='__main__':
    days=inputs()
    macro={r['day']:r['event'] for r in read('macro.csv')}
    labels=regimes.label(days,macro)
    ledger,coverage=build(days)
    write('ledger',ledger)
    write('coverage',coverage)
    write('summary',summarize(ledger))
    write('sessions',[dict(day=r['day'],close=r['close'],strict=r['strict'],
                           event=macro.get(r['day'],''),**labels[r['day']]) for r in days])
    write('attribution',regimes.compare(labels,[r for r in ledger if r['market']=='NQ'
                                                and r['direction']=='continue']))
