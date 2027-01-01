"""WT01–30. Python 3.11+. python study.py data | python study.py futures"""
import csv
from datetime import datetime, timezone, timedelta
from statistics import median
from pathlib import Path
import math
import sys
import json
import hashlib

sys.path.append(str(Path(__file__).resolve().parents[1]/'wt36'))
from wt36 import fill
from crosscheck import check

STEP = timedelta(minutes=15)
MODES = ['base','wide','confirm','short','btc24','vol','half','fixed']


def levels(bars,k,width):
    prior = bars[k-width:k]
    if bars[k][3] > max(b[1] for b in prior):
        return 1
    if bars[k][3] < min(b[2] for b in prior):
        return -1
    return 0


def volume(bars,k):
    total = bars[k-1][4] + bars[k-2][4]
    return 2*bars[k][4]/total if total else 0


def trend(btc,k,d,mode):
    return (d*(btc[k][3]-btc[k-4][3])>0 and
            (mode!='btc24' or d*(btc[k][3]-btc[k-96][3])>0))


def pressure(bars,k,d,mode,oi,liqs):
    if mode=='flow':
        return len(bars[k])>5 and d*(2*bars[k][5]-bars[k][4])>0
    if mode=='oi':
        return k in oi and k-4 in oi and oi[k]>oi[k-4]
    if mode=='liq':
        # Verified liquidation notionals signed buy minus sell from completed bar only.
        return k in liqs and d*liqs[k]>0
    return True


def scan(data,i,mode,oi,liqs):
    k = i-2 if mode=='confirm' else i-1
    choices=[]
    for s,bars in data.items():
        if s=='BTC':
            continue
        v=volume(bars,k)
        if v<2.5:
            continue
        d=levels(bars,k,96 if mode=='wide' else 20)
        if not d or (mode=='short' and d>0) or not trend(data['BTC'],k,d,mode):
            continue
        if mode=='confirm':
            prior=bars[k-20:k]
            mark=max(b[1] for b in prior) if d==1 else min(b[2] for b in prior)
            if d*(bars[k+1][3]-mark)<=0:
                continue
        if pressure(bars,k,d,mode,oi.get(s,{}),liqs.get(s,{})):
            choices.append((-v,s,d))
    return min(choices) if choices else None


def execute(data,signals,start,end):
    pos=None
    for i in range(start,end):
        if not pos and signals[i]:
            _,s,d=signals[i]
            pos=(i,s,d,data[s][i][0])
        if pos:
            j,s,d,p=pos
            hit=fill(data[s][i][:5],p,d,i==end-1)
            if hit:
                yield (j,i,s,d,p,*hit)
                pos=None


def size(mode,bars,j,loss,cash,lev):
    factor=1
    if mode=='vol':
        spans=[(x[1]-x[2])/x[3] for x in bars[j-96:j]]
        recent=sum(spans[-4:])/4
        factor=min(1,median(spans)/recent) if recent else 1
    if mode=='half' and loss:
        factor=.5
    return (150 if mode=='fixed' else cash)*lev*factor


def account(data,rates,gaps,trades,mode,cost=.0007,lev=2/3):
    cash=peak=150.
    dd=carry=0.
    missing=wins=0
    loss=False
    for j,i,s,d,p,q,_ in trades:
        held=range(j+1,i+1)
        if any(t in gaps[s] for t in held):
            missing+=1
            continue
        units=size(mode,data[s],j,loss,cash,lev)/p
        paid=d*units*sum(data[s][t][0]*rates[s][t] for t in held if t in rates[s])
        pnl=units*(d*(q-p)-cost*(p+q))-paid
        carry+=paid
        cash=max(0,cash+pnl)
        loss=pnl<0
        wins+=pnl>0
        peak=max(peak,cash)
        dd=max(dd,1-cash/peak)
        if not cash:
            break
    return cash,100*dd,missing,wins,carry


def study(label,data,rates,gaps,oi,origin,start,end,liqs=None):
    if start<97 or any(len(b)<end for b in data.values()):
        raise ValueError('history')
    liqs=liqs or {}
    modes=MODES.copy()
    if all(len(b[start])==6 for b in data.values()):
        modes.append('flow')
    if all(oi.get(s) for s in data if s!='BTC'):
        modes.append('oi')
    if all(liqs.get(s) for s in data if s!='BTC'):
        modes.append('liq')
    report=[]
    for mode in modes:
        signals={i:scan(data,i,mode,oi,liqs) for i in range(start,end)}
        trades=list(execute(data,signals,start,end))
        def value(group,fee=.0007,lev=2/3):
            return account(data,rates,gaps,group,mode,fee,lev)
        cash,dd,missing,wins,carry=value(trades)
        if mode=='base':
            assert math.isclose(check(data,rates,gaps,start,end,trades),cash,abs_tol=1e-8)
        blocks=[value(execute(data,signals,i,i+144),lev=20)[0]
                for i in range(start,end-143,144)]
        months={}
        for t in trades:
            months.setdefault((origin+STEP*t[0]).strftime('%Y-%m'),[]).append(t)
        daily={}
        for t in trades:
            daily.setdefault((origin+STEP*t[0]).date(),[]).append(t)
        best=set(sorted(daily,key=lambda key:value(daily[key])[0],reverse=True)[:3])
        reduced=[t for t in trades if (origin+STEP*t[0]).date() not in best]
        row=[label,mode,len(trades),missing,wins,cash,dd,carry,value(trades,.0014)[0],
             value(reduced)[0],len(blocks),sum(x>150 for x in blocks),median(blocks),
             max(blocks),sum(x>=4560 for x in blocks),value(trades,lev=20)[0],
             ';'.join(k+'='+str(round(value(v)[0],2)) for k,v in months.items())]
        if mode=='fixed':
            row[10:16]=[None]*6  # fixed 3000 nominal can exceed available collateral
        report.append([round(x,6) if isinstance(x,float) else x for x in row])
        print('WTROW',json.dumps(report[-1],separators=(',',':')),flush=True)
    return report


def local(folder):
    rows=[]
    for label,day,coins in [('early','2026-07-04',['SOL','SUI','BTC']),
                            ('late_pair','2026-10-02',['SOL','SUI','BTC']),
                            ('late','2026-10-02',['SOL','SUI','BTC','HYPE'])]:
        origin=datetime.fromisoformat(day).replace(tzinfo=timezone.utc)-97*STEP
        data={}
        for s in coins:
            bytime={}
            for f in Path(folder).glob(s+'*.json'):
                for x in json.loads(f.read_text()):
                    t=datetime.fromisoformat(x['t'])
                    b=tuple(float(x[k]) for k in 'ohlcv')
                    o,h,l,c,v=b
                    if not (all(map(math.isfinite,b)) and 0<l<=min(c,o)<=max(c,o)<=h
                            and v>=0 and bytime.setdefault(t,b)==b):
                        raise ValueError((s,t))
            data[s]=[bytime[origin+STEP*i] for i in range(97+8640)]
            print(label,s,hashlib.sha256(json.dumps(data[s]).encode()).hexdigest())
        rows+=study(label,data,{s:{} for s in coins},{s:set() for s in coins},{},origin,97,8737)
    return rows


if __name__=='__main__':
    if sys.argv[1]=='futures':
        import futures
        data,rates,gaps,oi=futures.get(manifest='sources.json')
        liqs=futures.liquidations('liq.json')
        origin=datetime.fromtimestamp(futures.START/1000,timezone.utc)
        # 97-bar warmup required by long lookback. Same first bar for all variants.
        rows=study('annual',data,rates,gaps,oi,origin,97,futures.COUNT,liqs)
        rows+=study('pre',data,rates,gaps,oi,origin,97,futures._index(futures.stamp(2026,10)),liqs)
    else:
        rows=local(sys.argv[1])
    with open('comparison.csv','w',newline='') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow('sample mode trades excluded wins balance drawdown_pct funding_paid double_cost omit_best3_days blocks positive20 median20 max20 target20 balance20 months'.split())
        out.writerows(rows)
