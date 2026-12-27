"""Reconcile #2783 and mark the paired ALGO and rotation sleeves. UTC, USDT."""
from collections import defaultdict
import csv
from datetime import datetime, timezone
from functools import lru_cache
import json
from math import isfinite, isclose
from pathlib import Path
import sys

M = 60000
Q = 15*M
DAY = 96*Q
WINDOWS = {'early': (1643414400000,1704067200000), 'OKX': (1706486400000,1796083200000)}
BOOKS = ('algo_half','183_half')


@lru_cache(None)
def market(root, era, coin):
    if coin == 'ALGO':
        rates = json.loads((root/'m194/ALGO_bars.json').read_bytes())['rates']
        return {}, {int(t):r for t,r in rates.items() if int(t)<WINDOWS[era][1]}
    if coin not in ('ETH','XRP','ADA','DOGE','SOL'):
        raise ValueError('unexpected market')
    if era == 'early':
        import historical185 as h
        _,prices,rates = h.market(root,coin)
        files = [h.source(root,coin,m,False)[0] for m in h.MONTHS]
        files.extend(p for p,_ in h.supplements(root,coin))
        for path in files:
            for r in h.rows(path):
                if float(r[5])<=0:
                    prices[int(r[0])] = None
        return prices,rates
    data = json.loads((root/('m193' if coin=='ETH' else 'm195transfer')/(coin+'.json')).read_bytes())
    return ({b['time']: b['open'] if b['volume']>0 else None for b in data['bars']
             if b['time']<WINDOWS[era][1]}, {int(t):r for t,r in data['rates'].items() if int(t)<WINDOWS[era][1]})


def path(root,era,coin,a,b):
    if not WINDOWS[era][0]<=a<b<WINDOWS[era][1]:
        raise ValueError('window')
    prices,rates = market(root,era,coin)
    if coin == 'ALGO':
        raw = json.loads((root/'m195/paths'/f'{a-5*M}.json').read_bytes())
        prices = {r['time']:r['open'] if r['volume']>0 else None for r in raw if a<=r['time']<=b}
        if any(t not in rates for t in range((a//(32*Q)+1)*32*Q,b+1,32*Q)):
            raise ValueError('missing ALGO settlement')
    return prices, rates


def mark(prices,rates,a,b,size,bp,missing=None):
    """Mark liquidation at each 15m opening price and exact exit. No forward fills."""
    if not 0<size<float('inf') or bp not in (7,14) or a>=b:
        raise ValueError('invalid contract')
    x = prices[a]
    if not x or not 0<x<float('inf'):
        raise ValueError('bad entry')
    units = size/x
    funding = 0.
    for t in sorted(set(range(((a+Q-1)//Q)*Q,b,Q)) | {b}):
        p = prices.get(t)
        if p is None or not 0<p<float('inf'):
            if missing is not None and t!=b and t not in rates and t%DAY:
                missing.add(t)
                continue
            raise ValueError(('missing mark',t))
        if t>a and t in rates:
            funding -= units*p*rates[t]
        fees = (x+p)*units*bp/10000
        net = units*(p-x)+funding-fees
        if not isfinite(net):
            raise ValueError('invalid value')
        yield t,net,fees,funding


def dd(series):
    peak = 1000.
    worst = 0.
    for value in series:
        peak=max(peak,value)
        worst=max(worst,100*(1-value/peak))
    return worst


def evaluate(root,era,bp,rows,daily):
    changes = {s:defaultdict(float) for s in BOOKS}
    realized = defaultdict(float)
    exposure = defaultdict(float)
    common = defaultdict(set)
    missing = set()
    fees = carry = 0.
    for r in rows:
        a,b = int(r['entry']),int(r['exit'])
        coin,s = r['symbol'],r['base']
        size = float(r['size'])
        prices,rates = path(root,era,coin,a,b)
        prev = 0.
        for t,net,c,f in mark(prices,rates,a,b,size,bp,missing):
            changes[s][t] += net-prev
            prev=net
        if not isclose(net,float(r['pnl']),abs_tol=1e-6):
            raise ValueError(('exit mismatch',era,bp,r,net))
        if coin=='ALGO':
            common[a,b].add(s)
            exposure[a]+=size
            exposure[b]-=size
        fees+=c
        carry+=f
        realized[b]+=net
    opening,closing=WINDOWS[era]
    nav={s:500. for s in BOOKS}
    closed=1000.
    closed_path=[]
    marked_path=[]
    for t in sorted(set().union(*changes.values(),range(opening+DAY,closing+1,DAY))):
        for s in BOOKS:
            nav[s]+=changes[s].get(t,0)
            if t%DAY==0:
                d=datetime.fromtimestamp((t-DAY)/1000,timezone.utc).date()
                daily.writerow([era,bp,d,s,round(nav[s],10)])
        closed+=realized[t]
        closed_path.append(closed)
        if t%Q==0 and t not in missing:
            marked_path.append(sum(nav.values()))
    if not isclose(closed,sum(nav.values()),abs_tol=1e-6):
        raise ValueError('terminal equity')
    from itertools import accumulate
    return [era,bp,len(rows),len(missing),sum(len(s)==2 for s in common.values()),
            *[round(v,6) for v in (max(accumulate(exposure[k] for k in sorted(exposure)),default=0),
                closed-1000,fees,carry,dd(closed_path),dd(marked_path))]]


def run(root,source,daily):
    groups=defaultdict(list)
    for r in csv.DictReader(source):
        groups[r['era'],int(r['bp'])].append(r)
    if set(groups)!={(era,bp) for era in WINDOWS for bp in (7,14)}:
        raise ValueError('cases')
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('era bp bookings missing_intervals shared_ALGO peak_ALGO_entry_notional net model_cost signed_funding closed_dd_pct mtm15_dd_pct'.split())
    daily=csv.writer(daily,lineterminator='\n')
    daily.writerow('era bp date base nav'.split())
    for key,rows in sorted(groups.items()):
        out.writerow(evaluate(root,*key,rows,daily))


if __name__=='__main__':
    with open(sys.argv[2]) as source, open(sys.argv[3],'w') as daily:
        run(Path(sys.argv[1]),source,daily)
