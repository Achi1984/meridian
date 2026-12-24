"""M13.68. Execution sensitivity only. Frozen quantities, signals and funding.

Delay each price by one minute. Never improve on the original stop fill.
The adverse-only column additionally discards all favorable changes per leg.
Prior turnover is not executable depth. Binance depth is a prior-day snapshot.
"""
import csv
import gzip
import json
import math
import sys
from datetime import date,timedelta
from pathlib import Path
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'ok65'))
from source65 import paths


def key(r):
    return r.venue,r.coin,str(r.day)[:10]


def inputs():
    data={}
    with (ROOT/'events2329.csv').open() as f:
        book={(r['coin'],r['day']):float(r['depth']) if r['depth'] else None
              for r in csv.DictReader(f) if r['age']=='7' and r['phase']=='flat'}
    with (HERE/'prior.csv').open() as f:
        prior={(r['venue'],r['coin'],r['day']):float(r['last']) if r['last'] else np.nan
               for r in csv.DictReader(f)}
    with (HERE/'follow.csv').open() as f:
        follow={(r['venue'],r['coin'],r['day']):float(r['open_next']) if r['open_next'] else np.nan
                for r in csv.DictReader(f)}
    for r in paths():
        k='OKX',r['inst'].replace('-USDT-SWAP','USDT'),r['day']
        bars=np.array([[r['bars'][str(i)][j] for j in (0,4)] for i in range(7201)],float)
        data[k]=(np.r_[bars[:,0],follow.get(k,np.nan)],np.r_[prior[k],bars[:-1,1]],None)
    wanted={(c,str(date.fromisoformat(d)+timedelta(days=5))) for c,d in book}
    daily={}
    for i in range(8):
        with (ROOT/f'days{i}.csv').open() as f:
            for c,d,x,*_ in csv.reader(f):
                if (c,d) in wanted: daily[c,d]=float(x)
    for i in range(8):
        with gzip.open(ROOT/f'seven/raw{i}.gz') as f:
            for c,d,rows,_,_,err in map(json.loads,f):
                k='Binance',c,d
                if err or len(rows)!=7200 or d>'2026-11-25': raise ValueError(k)
                a=np.asarray(rows)
                final=daily[c,str(date.fromisoformat(d)+timedelta(days=5))]
                data[k]=(np.r_[a[:,0],final,follow.get(k,np.nan)],np.r_[prior[k],a[:,4]],book[c,d])
    return data


def fraction(notional,quote):
    if quote is not None and math.isfinite(quote) and quote>0:
        return 100*notional/quote
    return np.nan


def legs(r,prices,prior,depth):
    end=int(r.minutes)
    part=None if pd.isna(r.partial) else int(r.partial)
    if not 0<end<=7200 or (part is not None and not 0<part<end):
        raise ValueError('bad time')
    if r.reason not in ('time','stop') or r.bp!=10:
        raise ValueError('unexpected scenario')
    units=r.amount/prices[0]
    plan=[('entry',0,units)]
    if part is not None:
        units/=2
        plan.append(('partial',part,units))
    plan.append(('exit',end,units))
    for label,i,qty in plan:
        price,delayed=prices[i],prices[i+1]
        if not math.isfinite(price) or price<=0: raise ValueError('price')
        if not math.isfinite(delayed) or delayed<=0: delayed=np.nan
        if label=='exit' and r.reason=='stop':
            price=max(1.10*prices[0],prices[i-1],price)
            if np.isfinite(delayed): delayed=max(delayed,price)
        notional=qty*price
        side=1 if label=='entry' else -1
        delta=qty*(delayed-price)*(side-r.bp/10000)
        yield dict(leg=label,coin=r.coin,minute=i,notional=notional,delta=delta,
                   participation=fraction(notional,prior[i]),zero_volume=prior[i]==0,
                   depth_pct=fraction(notional,depth) if i==0 else np.nan)


def summary(g):
    valid=g.participation.notna()
    complete=g.delta.notna().all()
    return dict(n=len(g),known=int(valid.sum()),zero_volume=int(g.zero_volume.sum()),
                over1=int((g.participation>1+1e-10).sum()),max_pct=g.participation.max(),
                max_coin=g.loc[g.participation.idxmax(),'coin'] if valid.any() else '',
                depth_n=g.depth_pct.count(),depth_over1=int((g.depth_pct>1+1e-10).sum()),
                max_depth_pct=g.depth_pct.max(),delay_known=g.delta.count(),
                delta=g.delta.sum() if complete else np.nan,
                adverse=g.delta.clip(upper=0).sum() if complete else np.nan)


def run(ledgers):
    data=inputs()
    rows=[]
    for (venue,mode),f in ledgers.loc[ledgers.bp==10].groupby(['venue','mode']):
        batches=[]
        for r in f.itertuples():
            items=list(legs(r,*data[key(r)]))
            if hasattr(r,'fees') and abs(sum(x['notional'] for x in items)*.001-r.fees)>1e-7:
                raise ValueError(('fee check',key(r)))
            batches.extend(items)
        frame=pd.DataFrame(batches)
        for label in ('entry','partial','exit','all'):
            sub=frame if label=='all' else frame[frame.leg==label]
            stats=summary(sub)
            if label=='all':
                stats.update(net=f.net.sum(),delay_net=f.net.sum()+stats['delta'],
                             adverse_net=f.net.sum()+stats['adverse'])
            rows.append(dict(venue=venue,mode=mode,leg=label,**stats))
    result=pd.DataFrame(rows)
    result.to_csv(HERE/'stress.csv',index=False,float_format='%.10f')
    return result
