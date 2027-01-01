"""QT261–275. Offline, independent portfolios for BTC71 signals."""
import csv
from datetime import date
from itertools import product
from math import fsum, isfinite
from pathlib import Path
import sys

COINS = {'ETH', 'SOL', 'DOGE', 'STX', '1000PEPE', 'ALGO'}
CASES = tuple(product((3, 5, 10), (11, 22)))
CAP = .01
START = 1000.


def weight(returns):
    """Fraction of equity for the entire basket, using closed events only."""
    x = tuple(float(r) for r in returns)
    if any(not isfinite(r) or r < -1 for r in x):
        raise ValueError('invalid margin return')
    n = len(x)
    if n < 30 or fsum(x) <= 0:
        return 0.
    lo, hi = 0., 1.
    for _ in range(50):
        mid = (lo + hi) / 2
        if fsum(r / (1 + mid*r) for r in x) > 0:
            lo = mid
        else:
            hi = mid
    return min(CAP, lo/4 * n/(n+30))


def events(rows):
    """Guard against partial baskets, conflicting sides and overlapping holds."""
    grid = {}
    labels = {}
    for row in rows:
        day = date.fromisoformat(row['date'])
        year, side, lev, bp = [int(row[k]) for k in ('year', 'side', 'lev', 'bp')]
        group, symbol = row['group'], row['symbol']
        r = float(row['pnl'])
        flag = str(row['hit']).lower()
        if (day.year != year or not date(2025,1,1) <= day <= date(2026,11,27)
                or side not in (-1, 1) or (lev, bp) not in CASES
                or symbol not in COINS or group not in ('lag', 'strong')
                or not isfinite(r) or r < -1 or flag not in ('0','1','true','false')):
            raise ValueError('invalid leg')
        hit = int(flag in ('1','true'))
        if hit and r != -1:
            raise ValueError('hit without full loss')
        if (labels.setdefault(day, side) != side or
                labels.setdefault((day,symbol), group) != group):
            raise ValueError('inconsistent direction or rank')
        basket = grid.setdefault(day, {}).setdefault((lev,bp), {})
        if symbol in basket:
            raise ValueError('duplicate leg')
        basket[symbol] = (group, r, hit)
    days = sorted(grid)
    if not days or days[0].year != 2025 or days[-1].year != 2026:
        raise ValueError('need history and evaluation')
    if any((b-a).days < 4 for a,b in zip(days,days[1:])):
        raise ValueError('overlap or cooldown')
    for day in days:
        if set(grid[day]) != set(CASES):
            raise ValueError('missing scenario')
        for basket in grid[day].values():
            if set(basket) != COINS or sum(v[0]=='lag' for v in basket.values()) != 3:
                raise ValueError('incomplete basket')
    return [(day,labels[day],grid[day]) for day in days]


def replay(samples, group, lev, bp):
    ref, tape = [], []
    tags = dict(group=group, lev=lev, bp=bp)
    nav = peak = START
    dd = 0.
    for day, side, grid in samples:
        legs = [v for v in grid[lev,bp].values() if group == 'all' or v[0] == group]
        r = fsum(v[1] for v in legs)/len(legs)
        if day.year == 2026:
            w = weight(ref)
            reason = 'take' if w else ('warmup' if len(ref)<30 else 'no_edge')
            margin = nav*w
            gain = margin*r
            # One-event counterfactual on the same starting equity. No reinvestment here.
            alt = nav*CAP*r
            nav += gain
            peak = max(peak,nav)
            dd = max(dd,1-nav/peak)
            tape.append(dict(**tags,date=day,side=side,n_prior=len(ref),reason=reason,
                             margin_return=r,reference_hits=sum(v[2] for v in legs),
                             weight=w,margin=margin,notional=margin*lev,
                             pnl=gain,if_one_pct=alt,equity=nav))
        ref.append(r)
    mean = fsum(x['weight'] for x in tape)/len(tape)
    result = dict(**tags,n=len(tape),used=sum(x['weight']>0 for x in tape),
                  mean_weight=mean,end_usdt=nav,dd_pct=100*dd)
    for name,w in [('fixed',CAP),('matched',mean)]:
        equity = high = START
        worst = 0.
        for x in tape:
            equity *= 1+w*x['margin_return']
            high = max(high,equity)
            worst = max(worst,1-equity/high)
        result[name+'_usdt'] = equity
        result[name+'_dd_pct'] = 100*worst
    for name,side in [('long',1),('short',-1)]:
        part = [x for x in tape if x['side']==side]
        result[name+'_n'] = len(part)
        result[name+'_used'] = sum(x['weight']>0 for x in part)
        result[name+'_pnl'] = fsum(x['pnl'] for x in part)
    skipped = [x['if_one_pct'] for x in tape if not x['weight']]
    result['missed_usdt'] = fsum(max(v,0.) for v in skipped)
    result['avoided_usdt'] = fsum(max(-v,0.) for v in skipped)
    return result,tape


def write(path,rows):
    with open(path,'w',newline='',encoding='utf-8') as f:
        out = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator=chr(10))
        out.writeheader()
        for row in rows:
            out.writerow({k:format(v,'.11g') if isinstance(v,float) else v for k,v in row.items()})


def run(source='legs.csv'):
    with Path(source).open(newline='',encoding='utf-8') as f:
        data=events(csv.DictReader(f))
    accounts,tape=[],[]
    for lev,bp in CASES:
        for group in ('lag','strong','all'):
            summary,detail=replay(data,group,lev,bp)
            accounts.append(summary)
            tape.extend(detail)
    write('accounts.csv',accounts)
    write('tape.csv',tape)


if __name__=='__main__':
    run(*sys.argv[1:])
