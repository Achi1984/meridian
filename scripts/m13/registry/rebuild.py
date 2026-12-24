"""M13.34. Read-only, independent replay of the two frozen joint books."""
import csv
import gzip
import json
import statistics as stats
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import numpy as np


def ordinal(day):
    if day >= '2026-12-01':
        raise ValueError('outside frozen period')
    return date.fromisoformat(day).toordinal()


def changes(series, day, n):
    points = [series[i] for i in range(day-n-1, day)]
    return [b/a-1 for a,b in zip(points, points[1:])]


def candidates(root):
    prices = defaultdict(dict)
    for i in range(8):
        with (root/f'days{i}.csv').open() as f:
            for c,d,x,_,volume in csv.reader(f):
                if d < '2026-12-01' and float(volume)>0:
                    prices[c][ordinal(d)] = float(x)
    listings = {}
    with (root/'events2329.csv').open() as f:
        for r in csv.DictReader(f):
            start = ordinal(r['day'])-int(r['age'])
            if listings.setdefault(r['coin'],start)!=start:
                raise ValueError('inconsistent listing')
    wanted = {}
    btc = prices['BTCUSDT']
    for coin,start in listings.items():
        for age,side in [(60,-1),(90,1)]:
            day = start+age
            if ordinal('2021-12-01')<=day and day+5<date(2026,12,1).toordinal():
                if side*(btc[day-1]/btc[day-31]-1)>.05:
                    wanted[coin,str(date.fromordinal(day))] = side
    return prices,wanted


def records(root,prefix):
    for i in range(8):
        with gzip.open(root/f'{prefix}{i}.gz','rt') as f:
            yield from map(json.loads,f)


def sources(root,wanted):
    rates = {}
    for i in range(8):
        with (root/f'extra{i}.jsonl').open() as f:
            for c,d,_,_,_,rows in map(json.loads,f):
                if wanted.get((c,d))==-1:
                    rates[c,d] = [[h*60,*r] for h,*r in rows if 0<=h<=120]
    for c,d,bars,_,_,error in records(root,'dyn/raw'):
        if wanted.get((c,d))==-1:
            if error or len(bars)!=7200 or rates[c,d][-1][0]!=7200:
                raise ValueError((c,d))
            yield (c,d),bars,rates[c,d]
    patch = {(r['coin'],r['day']):r for r in records(root,'neighbor_extra')}
    for r in records(root,'neighbor'):
        key = r['coin'],r['day']
        if wanted.get(key)==1:
            if r['errors']:
                r = patch[key]
            yield key,r['bars'],r['rates']


def path(side,x,y,dist,bars,rates):
    a = np.asarray(bars,dtype=float)[:,:4]
    limit = 1-side*dist
    touch = a[:,2]<=x*limit*(1+1e-13) if side==1 else a[:,1]>=x*limit*(1-1e-13)
    end = int(touch.argmax())+1 if touch.any() else 7200
    if len(a)<end or a[0,0]!=x or not np.isfinite(a[:end]).all() or a[:end].min()<=0:
        raise ValueError('bars')
    p = np.append(a[:end,0],a[end,0] if end<len(a) else y)/x
    if touch.any():
        p[-1] = side*min(side*limit,side*p[-2],side*p[-1])
    take = next((i+2 for i,close in enumerate(a[:end-2,3]) if side*(close-x*(1+side*dist))>=0),None) if end>2 else None
    proceeds = p.copy()
    exposure = p.copy()
    if take:
        proceeds[take:] = (p[take:]+p[take])/2
        exposure[take:] /= 2
    funding = np.zeros(end+1)
    if not rates or rates[0][0]!=0 or end-rates[-1][0]>=60:
        return 'bounds'
    last = 0
    for m,h,r,mark in rates[1:]:
        if last>=end:
            break
        if h not in (1,2,4,8) or m-last!=60*h:
            return 'gap'
        if m>end:
            break
        if not mark or mark<=0 or not np.isfinite(r*mark):
            return 'mark'
        funding[m] = -side*r*mark/x*(.5 if take and m>take else 1)
        last = m
    return SimpleNamespace(side=side,dist=dist,end=end,take=take,reason='stop' if touch.any() else 'time',
                           funding=funding.cumsum(),proceeds=proceeds,exposure=exposure)


def prepare(root):
    prices,wanted = candidates(root)
    print('candidates',Counter(wanted.values()),flush=True)
    signals = defaultdict(dict)
    for (c,d),bars,rates in sources(root,wanted):
        day = ordinal(d)
        dist = min(.30,max(.08,2*stats.stdev(changes(prices[c],day,14))))
        s = path(wanted.pop((c,d)),prices[c][day],prices[c][day+5],dist,bars,rates)
        if isinstance(s,str):
            print('excluded',c,d,s)
        else:
            signals[day][c] = s
    print('no path',wanted)
    if Counter(wanted.values())!={-1:6} or sum(map(len,signals.values()))!=335:
        raise ValueError('coverage changed')
    return prices,signals


def limits(eq,peak,used,margin,s,fee):
    loss = s.dist+fee*(2-s.side*s.dist)
    scale = 1 if eq>.95*peak else .5 if eq>.90*peak else .25 if eq>.85*peak else 0
    budget = min(.005*scale*eq,.015*eq-used)
    amount = max(0,min(100,budget/loss,(eq-margin)/(.5+2*fee)))
    return amount,amount*loss


def replay(prices,signals,bp):
    cash = peak = 1000.
    fee = bp/10000
    totals = Counter(available=sum(map(len,signals.values())),capacity=0,correlation=0,missing_corr=0,risk=0)
    live = {}
    trades = {}
    for d in range(min(signals),max(signals)+5):
        # Each column is a minute. Pad closed legs with realized cash and zero exposure.
        equity = np.full(1441,cash)
        gross = np.zeros(1441)
        def add(p):
            first = (d-p.start)*1440
            n = min(len(p.pnl)-first,1441)
            equity[:n] += p.pnl[first:first+n]
            equity[n:] += p.pnl[-1]
            gross[:n] += p.gross[first:first+n]
        for p in live.values():
            add(p)
        opening = equity[0]
        for c,s in sorted(signals.get(d,{}).items()):
            if len(live)>=3:
                totals['capacity']+=1
                continue
            try:
                correlations = [stats.correlation(changes(prices[c],d,30),changes(prices[b],d,30)) for b in live]
            except (KeyError, stats.StatisticsError):
                totals['missing_corr']+=1
                continue
            if any(abs(v)>=.7 for v in correlations):
                totals['correlation']+=1
                continue
            size,risk = limits(equity[0],peak,sum(p.risk for p in live.values()),gross[0]/2,s,fee)
            if not size:
                totals['risk']+=1
                continue
            fees = fee*(1+s.proceeds)
            pnl = size*(s.side*(s.proceeds-1)+s.funding-fees)
            live[c] = SimpleNamespace(start=d,pnl=pnl,gross=size*s.exposure,risk=risk)
            add(live[c])
            trades[str(date.fromordinal(d)),c] = dict(side=s.side,minutes=s.end,reason=s.reason,
                amount=size,planned=risk,net=pnl[-1],fees=size*fees[-1],funding=size*s.funding[-1],
                penalty=0,partial=str(s.take or ''),reduced='',restored='')
        tops = np.maximum.accumulate(np.maximum(peak,equity))
        if not np.all(equity>np.maximum(np.maximum(.05*gross,.85*tops),.97*opening)):
            raise ValueError('unexpected account halt')
        peak = tops[-1]
        totals['max_open'] = max(totals['max_open'],len(live))
        totals['max_margin'] = max(totals['max_margin'],gross.max()/2)
        totals['dd_pct'] = max(totals['dd_pct'],100*(1-equity/tops).max())
        for c,p in list(live.items()):
            if (d+1-p.start)*1440>=len(p.pnl)-1:
                cash += p.pnl[-1]
                del live[c]
    totals.update(n=len(trades),net=cash-1000,longs=sum(t['side']==1 for t in trades.values()),
                  partial=sum(bool(t['partial']) for t in trades.values()))
    weeks = Counter()
    for (day,_),t in trades.items():
        weeks[date.fromisoformat(day).isocalendar()[:2]] += t['net']
    totals.update(ex5=cash-1000-sum(sorted((x for x in weeks.values() if x>0),reverse=True)[:5]),
                  worst=min(t['net'] for t in trades.values()),
                  over_plan=sum(t['net'] < -t['planned']-1e-8 for t in trades.values()),
                  long_net=sum(t['net'] for t in trades.values() if t['side']==1))
    return trades,totals


def check(row,expected,key):
    for k,v in row.items():
        ok = v==expected[k] if isinstance(v,str) else abs(v-float(expected[k]))<=1e-7
        if not ok:
            raise ValueError((key,k,v,expected[k]))


def verify(ref,bp,trades,totals):
    with (ref/'validation'/f'full{bp}.csv').open() as f:
        remaining = trades.copy()
        for row in csv.DictReader(f):
            key = row['day'],row['coin']
            check(remaining.pop(key),row,key)
        if remaining:
            raise ValueError(list(remaining))
    with (ref/'neighbors'/'trials.csv').open() as f:
        expected, = [r for r in csv.DictReader(f) if (r['name'],r['block'],r['bp'])==('joint','full',str(bp))]
    check(totals,expected,bp)
    print(bp,'OK',dict(totals))


if __name__=='__main__':
    prices,signals = prepare(Path(sys.argv[1]))
    for bp in (10,20):
        rows,metrics = replay(prices,signals,bp)
        verify(Path(__file__).resolve().parents[1],bp,rows,metrics)
