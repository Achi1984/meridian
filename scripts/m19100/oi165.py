"""M19.162. First profitable OKX volume contraction, independent of OI.

The future return is an outcome only. No account or order access.
"""
from collections import defaultdict
import json
import math
from pathlib import Path
from statistics import median, mean

import numpy as np

from features135 import _index, _change
from history import guard, M
from oi135 import amounts, day
from portfolio120 import write
from transfer120 import SYMBOLS, START, END, STEP, quotes
from transfer155 import CHECKS


def first(bars,price,step):
    """Use only the last completed candle and two trailing 30-minute sums."""
    if step not in (1,15) or not 0<price<math.inf:
        raise ValueError('bar duration or price')
    h = 30//step
    for k in CHECKS:
        j = k//step
        rows = bars[j-2*h:j]
        if len(rows)!=2*h or any(not 0<=b['volume']<math.inf for b in rows):
            raise ValueError('volume')
        if not 0<rows[-1]['close']<math.inf:
            raise ValueError('close')
        prior,recent = [math.fsum(b['volume'] for b in batch) for batch in (rows[:h],rows[h:])]
        if recent<prior and rows[-1]['close']>price:
            return k
    return None


def pressure(table,j):
    change = _change(table['close'],j-3,j-1)
    v,b = table['volume'][j-2:j],table['buy'][j-2:j]
    if len(v)!=2 or len(b)!=2 or any(not 0<=x<=y<math.inf for x,y in zip(b,v)):
        raise ValueError('buyer volume')
    return change,math.fsum(b)/math.fsum(v) if math.fsum(v)>0 else None


def classify(oi,d):
    guard(d)
    amounts0 = []
    for lag in (35,5):
        value = float(oi.get(d-lag*M) or 'nan')
        amounts0.append(value if 0<value<math.inf else None)
    a,b = amounts0
    if None in amounts0:
        return a,b,'missing'
    return a,b,('down' if b<a else 'up' if b>a else 'flat')


def event(coin,t,bars,step,price,table,oi):
    guard(t+240*M)
    if [v['time'] for v in bars[:240//step]]!=list(range(t,t+240*M,step*M)):
        raise ValueError('timing')
    k = first(bars,price,step)
    row = dict(coin=coin,signal=t,first=k,perp_pct=None,buy_share=None,
               strong=False,oi_old=None,oi_new=None,group=None,next60_pct=None)
    if k is None:
        return row
    d = t+k*M
    change,buy = pressure(table,_index(d))
    row.update(perp_pct=100*change,buy_share=buy,strong=None if buy is None else change>0 and buy>.5)
    if not row['strong']:
        return row
    a,b,group = classify(oi,d)
    # Strictly after admission: close at d+60 versus the close at d.
    p = bars[k//step-1]['close']
    q = bars[(k+60)//step-1]['close']
    if not 0<q<math.inf:
        raise ValueError('outcome')
    row.update(oi_old=a,oi_new=b,group=group,next60_pct=100*(q/p-1))
    return row


def summary(rows):
    for scope in ('ALGO','peers',*SYMBOLS):
        cohort = [r for r in rows if (r['coin'] in SYMBOLS if scope=='peers' else r['coin']==scope)]
        for label in ('all','down','up','flat','missing'):
            y = [r['next60_pct'] for r in cohort if r['strong'] and label in ('all',r['group'])]
            yield dict(scope=scope,group=label,signals=len(cohort),
                       qualified=sum(r['first'] is not None for r in cohort),
                       missing_pressure=sum(r['strong'] is None for r in cohort),n=len(y),positive=sum(v>0 for v in y),negative=sum(v<0 for v in y),
                       mean_pct=mean(y) if y else None,median_pct=median(y) if y else None)


def run(root,audit):
    guard(END)
    root = Path(root)
    times = defaultdict(set)
    for row in audit:
        s,t = row['coin'],int(row['entry'])-5*M
        guard(t+240*M)
        if s not in ('ALGO',*SYMBOLS) or t in times[s] or not START<=t<END-240*M or t%STEP:
            raise ValueError('signal key')
        times[s].add(t)
    rows = []
    for s,signals in times.items():
        folder = root/('m193' if s in ('ALGO','ETH') else 'm195transfer')
        with np.load(folder/f'{s}_perp.npz',allow_pickle=False) as z:
            if not np.array_equal(z['time'],np.arange(START,END,STEP)):
                raise ValueError('perpetual grid')
            table = {k:z[k] for k in ('close','buy','volume')}
        if s=='ALGO':
            dates = {day(t+(k-lag)*M) for t in signals for k in CHECKS for lag in (35,5)}
            oi = amounts(root/'m194ctx',dates)
            for t in sorted(signals):
                bars = json.loads((root/f'm195/paths/{t}.json').read_bytes())
                rows.append(event(s,t,bars,1,bars[5]['open'],table,oi))
        else:
            bars = json.loads((folder/f'{s}.json').read_bytes())['bars']
            cache,hashes,oi = {},{},{}
            prices = {t:quotes(root/'m199transfer',s,t,hashes,cache)[0] for t in sorted(signals)}
            for data in cache.values():
                if data.keys() & oi.keys():
                    raise ValueError('duplicate OI')
                oi.update(data)
            for t,price in prices.items():
                i = _index(t)
                rows.append(event(s,t,bars[i:i+16],15,price,table,oi))
    guard(END)
    groups = list(summary(rows))
    write('oi165.csv',rows)
    write('summary165.csv',groups)
    return rows,groups


if __name__=='__main__':
    from study155 import prepare
    path = Path('/tmp')
    run(path,prepare(path)[-1])
