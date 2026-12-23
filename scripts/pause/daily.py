"""Intraday pauses only, frozen rules from #2282. Returns in basis points."""
from collections import deque
from datetime import date
from itertools import product
from math import isclose, isfinite
from statistics import fmean, median

POINT = {'NQ': 20, 'ES': 50}
GROUPS = {'eth': ('eth',), 'btc': ('btc',), 'both': ('eth', 'btc')}
FILTERS = ('base', 'volume', 'oi', 'volume_oi', 'beta')
STRATEGIES = {'reverse': -1, 'continue': 1}
PERIODS = ('2024-25', '2026')
FIELDS = ('market', 'group', 'filter', 'strategy', 'period')


def factors(history, event, coin):
    """OLS with intercept. history is the prior 26 valid sessions at most."""
    x = [r[coin] for r in history]
    y = [r['move'] for r in history]
    alpha = beta = pred = baseline = None
    if len(x) >= 12:
        baseline = median([r[coin+'_vol'] for r in history][-12:])
        mean_x, mean_y = fmean(x), fmean(y)
        denom = sum((v-mean_x)**2 for v in x)
        if denom > 0 and min(x) < max(x):
            beta = sum((v-mean_x)*(w-mean_y) for v,w in zip(x,y))/denom
            alpha = mean_y - beta*mean_x
            pred = alpha + beta*event[coin]
    oi = event[coin+'_oi']
    return dict(alpha=alpha, slope=beta, prediction=pred, median12=baseline,
                volume=baseline is not None and event[coin+'_vol'] > baseline,
                oi_rising=oi is not None and oi > 0,
                confirmed=pred is not None and pred*event['move'] > 0)


def summary_row(key, trades):
    long = [r['stress_bp'] for r in trades if r['side']=='long']
    short = [r['stress_bp'] for r in trades if r['side']=='short']
    stress = long + short
    trimmed = sorted(stress)[:-3]
    if min(len(long),len(short)) < 10:
        status = 'too_small'
    elif min(fmean(long),fmean(short),fmean(trimmed)) > 0:
        status = 'pass'
    else:
        status = 'failed'
    return dict(**dict(zip(FIELDS,key)), n=len(stress), long=len(long), short=len(short),
                net_bp=fmean(r['net_bp'] for r in trades) if trades else None,
                stress_bp=fmean(stress) if stress else None,
                trim_bp=fmean(trimmed) if trimmed else None,
                long_stress_bp=fmean(long) if long else None,
                short_stress_bp=fmean(short) if short else None, status=status)


def run(events):
    """Caller supplies only complete, time-validated windows. OI can be absent."""
    history = {m:deque(maxlen=26) for m in POINT}
    buckets = {k:[] for k in product(POINT,GROUPS,FILTERS,STRATEGIES,PERIODS)}
    ledger, diagnostics = [], []
    for r in sorted(events,key=lambda e:(e['day'],e['market'])):
        m = r['market']
        h = history[m]
        day = date.fromisoformat(r['day'])
        if day.weekday() > 3 or not 2024 <= day.year <= 2026 or day.isoformat()!=r['day']:
            raise ValueError('invalid session')
        if h and h[-1]['day']==r['day']:
            raise ValueError('duplicate session')
        if (not all(isfinite(r[k]) for k in ('move','btc','eth','entry','exit','btc_vol','eth_vol'))
                or min(r['entry'],r['exit'])<=0 or min(r['btc_vol'],r['eth_vol'])<0
                or any(r[k] is not None and not isfinite(r[k]) for k in ('eth_oi','btc_oi'))):
            raise ValueError('invalid observation')
        period = PERIODS[int(day.year==2026)]
        move = r['move']
        crossed = abs(move)>=10 or isclose(abs(move),10,abs_tol=1e-10,rel_tol=0)
        factors_by_coin = {c:factors(h,r,c) for c in ('eth','btc')}
        details = {c+'_'+k:v for c,d in factors_by_coin.items() for k,v in d.items()}
        diagnostics.append(dict(day=r['day'],market=m,period=period,train_n=len(h),
                                move=move, crossed=crossed, **details))
        h.append(r)
        if not crossed:
            continue
        entry, exit_px = r['entry'], r['exit']
        cost = 2*(2.50/POINT[m]+2*0.25)*10000/entry
        for group,coins in GROUPS.items():
            if not all(r[c]*move>0 for c in coins):
                continue
            vol = all(factors_by_coin[c]['volume'] for c in coins)
            oi = all(factors_by_coin[c]['oi_rising'] for c in coins)
            beta = all(factors_by_coin[c]['confirmed'] for c in coins)
            for name,valid in zip(FILTERS,(True,vol,oi,vol and oi,beta)):
                if not valid:
                    continue
                for strategy,sign in STRATEGIES.items():
                    key = m,group,name,strategy,period
                    side = sign if move>0 else -sign
                    gross = side*(exit_px-entry)*10000/entry
                    trade = dict(**dict(zip(FIELDS,key)),day=r['day'],
                                 side='long' if side>0 else 'short',entry=entry,exit=exit_px,
                                 gross_bp=gross,cost_bp=cost,net_bp=gross-cost,
                                 stress_bp=gross-2*cost)
                    ledger.append(trade)
                    buckets[key].append(trade)
    summaries = {key:summary_row(key,rows) for key,rows in buckets.items()}
    for key,row in summaries.items():
        row['both_pass'] = all(summaries[key[:-1]+(p,)]['status']=='pass' for p in PERIODS)
    return ledger,list(summaries.values()),diagnostics
