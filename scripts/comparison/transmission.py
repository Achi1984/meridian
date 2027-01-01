"""Frozen historical factor and next-session experiment #2272. No live access."""
import csv
import hashlib
import json
import math
import sys
import zipfile

DIGEST = '8349dd5a85b6064ebb87089501107ba6db44c118e0cd22f3f7ae1e56fdbaeef0'
CRYPTO = ('BTC-USD', 'ETH-USD')
ETFS = ('QQQ', 'SPY', 'GLD')
PAIRS = [(c,e) for c in CRYPTO for e in ETFS] + [('QQQ','GLD'), ('SPY','GLD')]


def mean(x):
    return math.fsum(x)/len(x)


def centered(x):
    mu = mean(x)
    return [v-mu for v in x]


def beta_corr(x,y):
    if len(x) != len(y):
        raise ValueError('unaligned')
    a,b = centered(x),centered(y)
    xy = math.fsum(i*j for i,j in zip(a,b))
    xx = math.fsum(i*i for i in a)
    yy = math.fsum(j*j for j in b)
    return xy/xx, xy/math.sqrt(xx*yy)


def hac_p(x):
    """One-sided H1 mean > 0. Bartlett lags 1..5, all covariances divide by n."""
    a = centered(x)
    variance = math.fsum(v*v for v in a)
    for lag in range(1,6):
        variance += 2*(1-lag/6)*math.fsum(i*j for i,j in zip(a,a[lag:]))
    if variance <= 0:
        return 1.
    z = math.fsum(x)/math.sqrt(variance)
    return .5*math.erfc(z/math.sqrt(2))


def holm(rows):
    bound = 0.
    for i,r in enumerate(sorted(rows,key=lambda r:r['p'])):
        bound = min(1.,max(bound,(len(rows)-i)*r['p']))
        r['p_holm'] = bound
        r['passes_window'] = (bound <= .05 and min(r['short_n'],r['long_n']) >= 30
                              and min(r['short_2_bp'],r['long_2_bp']) > 0)


def net_bp(side, target_return, fee_bp, mult):
    costs = fee_bp*(2+target_return)+(3 if side < 0 else 0)
    return side*target_return*10000 - mult*costs if side else 0.


def samples(source,target,days):
    """n-1 close pairs for description; n-2 next-day trades avoiding boundary leakage."""
    x = [source[t][1]/source[s][1]-1 for s,t in zip(days,days[1:])]
    y = [target[t][1]/target[s][1]-1 for s,t in zip(days,days[1:])]
    future = [target[t][1]/target[t][0]-1 for t in days[2:]]
    return x,y,future


def study(data,days,a,b):
    x,y,future = samples(data[a],data[b],days)
    beta,r = beta_corr(x,y)
    down_x,down_y = zip(*[(i,j) for i,j in zip(x,y) if i<0])
    down_beta,down_r = beta_corr(down_x,down_y)
    shocks = [(i,j) for i,j in zip(x,y) if i <= -.01]
    row = dict(first=days[0],last=days[-1],source=a,target=b,n=len(x),r=r,beta=beta,
               down_n=len(down_x),down_r=down_r,down_beta=down_beta,shock_n=len(shocks),
               shock_source_pct=100*mean([i for i,j in shocks]),
               shock_target_pct=100*mean([j for i,j in shocks]),
               falls_more_pct=100*mean([j<i for i,j in shocks]),
               next_n=len(future),next_beta=beta_corr(x[:-1],future)[0])
    sides = [int(i>=.01)-int(i<=-.01) for i in x[:-1]]
    for mult in (1,2):
        pnl = [net_bp(s,v,25 if b in CRYPTO else 10,mult) for s,v in zip(sides,future)]
        for label,sign in [('short',-1),('long',1),('all',None)]:
            active = [p for s,p in zip(sides,pnl) if s and (sign is None or s == sign)]
            row[label+'_n'] = len(active)
            prefix = f'{label}_{mult}_'
            row[prefix+'bp'] = mean(active)
            row[prefix+'win_pct'] = 100*mean([p>0 for p in active])
            row[prefix+'worst_bp'] = min(active)
        if mult==2:
            row['p'] = hac_p(pnl)
    return row


def main(path):
    with zipfile.ZipFile(path) as archive:
        raw = archive.read('inputs.json')
    if hashlib.sha256(raw).hexdigest()!=DIGEST:
        raise ValueError('wrong source')
    source = json.loads(raw)
    data = {k:{d:(op,c) for d,op,c in source[k]} for k in CRYPTO+ETFS}
    sessions = set(data['SPY'])
    if any(set(data[e])!=sessions for e in ETFS):
        raise ValueError('inconsistent sessions')
    rows = []
    for start,end in ((2019,2021),(2022,2025)):
        days = sorted(d for d in sessions if start<=int(d[:4])<=end)
        window = [study(data,days,a,b) for pair in PAIRS for a,b in (pair,pair[::-1])]
        holm(window)
        rows.extend(window)
    for row in rows:
        row['passes_both'] = all(r['passes_window'] for r in rows
                                  if (r['source'],r['target']) == (row['source'],row['target']))
    with open('factors.csv','w',newline='') as stream:
        writer = csv.DictWriter(stream,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(v,9) if isinstance(v,float) else v for k,v in row.items()})


if __name__ == '__main__':
    main(sys.argv[1])
