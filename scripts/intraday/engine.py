"""Frozen minute study #2274. Offline, 1x, USD or USD-like nominal returns."""
from bisect import bisect_left
import csv
from itertools import permutations
import json
import math

LAGS = (1, 5, 15, 30, 60)
CORE = ('NQ','ES','BTC','ETH')
FEES = dict(NQ=2,ES=2,BTC=25,ETH=25,GC=4,SI=4,CL=4,DX=4)
PAIRS = [(a,b) for a,b in permutations(FEES,2)
         if (a in CORE and b in CORE) or a in ('BTC','ETH') or b in ('BTC','ETH')]


def sign_p(days):
    """One-sided exact tail including ties. Flipping a subset subtracts twice its sum."""
    def subsets(values):
        sums = [0]
        for x in values:
            sums += [s+x for s in sums]
        return sums
    # Convert the represented floats to common binary integer units for exact comparisons.
    ratios = [float(x).as_integer_ratio() for x in days]
    denom = max((b for a,b in ratios),default=1)
    values = [a*(denom//b) for a,b in ratios]
    middle = len(values)//2
    left = subsets(values[:middle])
    right = sorted(-x for x in subsets(values[middle:]))
    return sum(len(right)-bisect_left(right,x) for x in left)/(1 << len(values))


def holm(values):
    high = 0.
    adjusted = {}
    for i,k in enumerate(sorted(values,key=values.get)):
        high = min(1.,max(high,(len(values)-i)*values[k]))
        adjusted[k] = high
    return adjusted


def correlation(points):
    if len(points)<2:
        return None,None
    x,y = zip(*points)
    mx,my = math.fsum(x)/len(x),math.fsum(y)/len(y)
    xx = math.fsum((v-mx)**2 for v in x)
    yy = math.fsum((v-my)**2 for v in y)
    xy = math.fsum((a-mx)*(b-my) for a,b in points)
    return (xy/math.sqrt(xx*yy) if xx*yy else None,xy/xx if xx else None)


def aligned(x,y,lag):
    # Source minute i ends lag minutes before target minute j ends.
    for i in range(1,len(x)-lag):
        j = i+lag
        if x[i-1] and x[i] and y[j-1] and y[j]:
            yield x[i][1]/x[i-1][1]-1,y[j][1]/y[j-1][1]-1


def block_bp(rows,i):
    block = rows[i:i+5]
    if len(block)==5 and all(block):
        return 10000*(block[-1][1]-block[0][0])/block[0][0]


def generate(x,y,lag,fee):
    for i in range(0,len(x)-9-lag,5):
        a,b = block_bp(x,i),block_bp(y,i)
        if a is None or b is None or abs(a)+1e-10 < 10:
            continue
        j = i+5+lag
        result = block_bp(y,j)
        if result is None:
            continue
        same = 1 if a>0 else -1
        sides = [('follow',same)]
        if a*b>0 and abs(b)+1e-10 >= max(20,1.5*abs(a)):
            sides.append(('reversal',-same))
        for rule,side in sides:
            raw = side*result
            cost = fee*(2+result/10000)+(3 if side<0 else 0)
            yield dict(rule=rule,signal_min=i,entry_min=j,exit_min=j+4,
                       source_bp=a,target_bp=b,entry=y[j][0],exit=y[j+4][1],
                       side='long' if side>0 else 'short',raw_bp=raw,
                       net_bp=raw-cost,stress_bp=raw-2*cost)


def summarize(events):
    row = dict(active_days=len({e['day'] for e in events}))
    for side in ('long','short','all'):
        items = [e for e in events if side=='all' or e['side']==side]
        n = len(items)
        row[side+'_n'] = n
        for kind in ('raw','net','stress'):
            vals = [e[kind+'_bp'] for e in items]
            prefix = side+'_'+kind
            row[prefix+'_bp'] = math.fsum(vals)/n if n else None
            row[prefix+'_win_pct'] = 100*sum(v>0 for v in vals)/n if n else None
            row[prefix+'_worst_bp'] = min(vals,default=None)
    return row


def valid(bar):
    return (isinstance(bar,(tuple,list)) and len(bar)==2
            and all(isinstance(v,(float,int)) and math.isfinite(v) and v>0 for v in bar))


def evaluate(obj,ledger):
    sessions = obj['sessions']
    symbols = obj['symbols']
    bars = {}
    for k in FEES:
        bars[k] = {}
        for d,n in sessions.items():
            items = obj['bars'].get(k,{}).get(d) or [None]*n
            if len(items)!=n:
                raise ValueError(f'wrong session size {k} {d}')
            bars[k][d] = [v if valid(v) else None for v in items]
    stats,groups,totals = [],{},{}
    for half,(lo,hi) in enumerate([('2026-11-24','2026-12-07'),('2026-12-08','2026-12-21')],1):
        dates = sorted(d for d in sessions if lo<=d<=hi)
        n = sum(sessions[d] for d in dates)
        pct = {k:100*sum(bool(v) for d in dates for v in bars[k][d])/n if n else 0. for k in FEES}
        for a,b in PAIRS:
            fee = 10 if b=='DX' and symbols.get(b)=='UUP' else FEES[b]
            for lag in LAGS:
                common = dict(half=half,source=a,target=b,lag=lag)
                coverage = dict(source_pct=pct[a],target_pct=pct[b])
                samples = []
                by_rule = {'follow':[],'reversal':[]}
                for d in dates:
                    x,y = bars[a][d],bars[b][d]
                    samples.extend(aligned(x,y,lag))
                    for e in generate(x,y,lag,fee):
                        e['day'] = d
                        ledger.writerow(dict(**common,**e))
                        by_rule[e['rule']].append(e)
                r,beta = correlation(samples)
                stats.append(dict(**common,**coverage,n=len(samples),r=r,beta=beta))
                for rule,events in by_rule.items():
                    key = (a,b,lag,rule)
                    row = dict(**common,rule=rule,**coverage,**summarize(events))
                    row['eligible_half'] = (min(pct[a],pct[b])>=90 and row['active_days']>=8
                                            and min(row['long_n'],row['short_n'])>=30
                                            and min(row['long_stress_bp'],row['short_stress_bp'])>0)
                    groups.setdefault(key,[]).append(row)
                    totals.setdefault(key,[]).extend(
                        math.fsum(e['stress_bp'] for e in events if e['day']==d) for d in dates)
    p = {k:sign_p(totals[k]) if all(r['all_n'] for r in rows) else 1. for k,rows in groups.items()}
    adjusted = holm(p)
    trades = []
    for k,rows in groups.items():
        passed = adjusted[k]<=.05 and all(r['eligible_half'] for r in rows)
        for row in rows:
            trades.append(dict(**row,p=p[k],p_holm=adjusted[k],passes_both=passed))
    return stats,trades


def main():
    with open('inputs.json') as f:
        obj = json.load(f)
    with open('ledger.csv','w',newline='') as f:
        fields = 'half source target lag rule day signal_min entry_min exit_min source_bp target_bp entry exit side raw_bp net_bp stress_bp'
        ledger = csv.DictWriter(f,fieldnames=fields.split(),lineterminator='\n')
        ledger.writeheader()
        stats,trades = evaluate(obj,ledger)
    for name,rows in [('statistics',stats),('trades',trades)]:
        with open(name+'.csv','w',newline='') as f:
            writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)


if __name__ == '__main__':
    main()
