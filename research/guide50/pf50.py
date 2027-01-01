"""PF01–10. Offline UTC replay. One basket in flight, net returns on 3x margin."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
from itertools import groupby
from math import fsum, isfinite, prod
from pathlib import Path
from statistics import mean
import csv
import json

BASE = Path(__file__).resolve().parent
LEDGER = BASE.parent/'guide20'/'ledger.txt'
if not LEDGER.exists():
    LEDGER = BASE/'ledger.txt'
LANES = ('trend', 'flush', 'algo', 'qt')
PINS = {
    'pf_algo.csv':'9d33e4667b3a1b94423d49e1b6a7a4966d9105ea66cb68534c0d4a2fa85392bd',
    'pf_legs.csv':'3770bbdcbf3edb5fcc7e5ccda6db774d9ac7f51ee96619fd0136961f8d78a061',
    'ledger.txt':'5ff4d95afda25390ede9db1ff2d1b696f4c5dfc58aba0c9531a2556549c115f3'
}


def stamp(text):
    return int(datetime.fromisoformat(text).replace(tzinfo=timezone.utc).timestamp())


TEST = stamp('2026-01-01')
WINDOWS = [(stamp(f'{y}-01-01'), stamp(f'{y}-12-01')) for y in (2025, 2026)]


def read(path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != PINS[path.name]:
        raise ValueError(f'changed source: {path.name}')
    return raw.decode().splitlines()


def margin(side, a, z, funding, bp):
    if side not in (-1, 1) or not all(isfinite(x) and x > 0 for x in (a, z)) or not isfinite(funding):
        raise ValueError('bad leg')
    return max(-1., 3*(side*(z-a)+funding-bp*.0001*(a+z))/a)


def sources(bp):
    if bp not in (11, 22):
        raise ValueError('unexpected costs')
    for line in read(LEDGER):
        if not line.startswith('FILL '):
            continue
        _,symbol,year,raw = line.split(' ',3)
        r = json.loads(raw)
        lane = r['lane']
        if lane not in ('trend','flush') or year=='2024':
            continue
        close = r['end'] + (14400 if lane=='trend' else 3600)
        yield (r['start'], close, lane, symbol.removesuffix('USDT'),
               margin(r['side'], r['entry'], r['exit'], r['funding'], bp))
    for row in csv.DictReader(read(BASE/'pf_algo.csv')):
        ts = stamp(row['time'])
        a,z,f = [float(row[k]) for k in ('in0','out0','fund0')]
        if row['state']!='1' or abs(margin(1,a,z,-f,7)/3-float(row['r0_7']))>1e-10:
            raise ValueError('ALGO reference mismatch')
        yield ts, ts+7200, 'algo', 'ALGO', margin(1,a,z,-f,bp)
    for row in csv.DictReader(read(BASE/'pf_legs.csv')):
        if int(row['bp'])!=bp:
            continue
        if row['minute']!='20' or row['hit']!='0':
            raise ValueError('QT reference mismatch')
        ts = stamp(row['date'])+1200
        yield ts, ts+72*3600, 'qt', row['coin'], float(row['ret'])


def weight(prior):
    """Quarter Kelly after 30 closed shadow events. No outcome of current event."""
    if any(not isfinite(x) or x < -1 for x in prior):
        raise ValueError('invalid margin return')
    n = len(prior)
    if n < 30 or fsum(prior)<=0:
        return 0.
    lo,hi = 0.,1.
    for _ in range(50):
        mid = (lo+hi)/2
        if fsum(x/(1+mid*x) for x in prior)>0:
            lo = mid
        else:
            hi = mid
    return min(.01, .25*lo*n/(n+30))


def schedule(legs, exclude=''):
    """Use entry dates for inclusion. Never re-use exposure at the exit stamp."""
    eligible = []
    for t,end,lane,coin,x in legs:
        if lane==exclude:
            continue
        if end<=t or not isfinite(x) or x < -1 or lane not in LANES:
            raise ValueError('invalid event')
        if any(start<=t<cut for start,cut in WINDOWS):
            eligible.append((t,end,lane,coin,x))
    busy = -1
    for t,g in groupby(sorted(eligible), lambda r:r[0]):
        rows = list(g)
        groups = defaultdict(dict)
        for _,_,lane,coin,x in rows:
            if coin in groups[lane]:
                raise ValueError('duplicate')
            groups[lane][coin] = x
        if 'qt' in groups and len(groups['qt'])!=3:
            raise ValueError('partial QT basket')
        if t<=busy:
            yield t, None, tuple(groups)
            continue
        busy = max(r[1] for r in rows)
        if busy > (TEST if t<TEST else WINDOWS[1][1]):
            # Unknown outcome. Reserve this basket until exit, do not value it.
            yield t, 'open', tuple(groups)
            continue
        yield t, mean(mean(d.values()) for d in groups.values()), tuple(groups)


def nominal_weight(prior):
    # Independent secondary check on nominal returns, no n/(n+30) shrinkage.
    if len(prior)<30:
        return 0.
    m2 = fsum(x*x for x in prior)
    return min(.03,max(0.,.25*fsum(prior)/m2)) if m2 else 0.


def simulate(legs, exclude='', audit=None):
    history, fixed, kelly, weights = [],[],[],[]
    second, used2, arms = [], 0, Counter()
    busy = opened = 0
    for t,x,lanes in schedule(legs,exclude):
        if x=='open':
            opened += 1
            continue
        if x is None:
            busy += int(t>=TEST)
            continue
        if t>=TEST:
            w = weight(history)
            alt = nominal_weight([r/3 for r in history])
            second.append(alt*x/3)
            used2 += int(alt>0)
            fixed.append(.01*x)
            weights.append(w)
            kelly.append(w*x)
            arms.update(lanes)
        if audit is not None:
            audit.append((t,'+'.join(lanes),x/3,len(history),3*w if t>=TEST else '',alt if t>=TEST else ''))
        history.append(x)
    return dict(open_at_cut=opened, warm=len(history)-len(fixed), events=len(fixed), busy=busy,
                used=sum(w>0 for w in weights), arms=dict(arms), fixed=stats(fixed),
                kelly=stats(kelly), alternate=stats(second), used2=used2)


def stats(returns):
    nav = peak = 1000.
    dd = 0.
    for r in returns:
        nav *= 1+r
        peak = max(peak,nav)
        dd = max(dd, 100*(1-nav/peak))
    return [round(x,4) for x in (nav,dd,1000*prod(1+r for r in sorted(returns)[:-1]))]


if __name__=='__main__':
    auditrows = []
    for bp in (11,22):
        data = list(sources(bp))
        for omit in ('',*LANES):
            sample = []
            result = simulate(data, omit, sample)
            print(bp,omit or 'all',json.dumps(result,sort_keys=True))
            if not omit:
                auditrows.extend([(bp,*row) for row in sample])
    with open('pf_samples.csv','w',newline='') as f:
        out = csv.writer(f,lineterminator='\n')
        out.writerow(['bp','utc','lanes','nominal_return','n_prior','qt_fraction','moment_fraction'])
        out.writerows(auditrows)
