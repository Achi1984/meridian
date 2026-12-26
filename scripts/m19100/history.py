"""Reproduce the 123 M19.78 signals and quantify fixed-cohort timing sensitivity.

python history.py scripts/m198 /tmp/m194/ALGO_bars.json /tmp/m195/paths > baseline.json
Supply frozen research CSVs and cached historical files, never a live feed.
No new entries are authorized. Minute 6 or later is counterfactual only.
"""
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import median
import sys
import time

M = 60000
LOCK = 1798758000000
RULES = {'Control':'wait', 'OI':'oi', 'Adaptive':'price_exit'}


def guard(t=0):
    if max(time.time_ns()//1000000,t) >= LOCK:
        raise ValueError('2027 locked')


def at(b, k):
    while k < len(b) and b[k]['volume'] == 0:
        k += 1
    if k >= len(b) or not b[k]['volume'] > 0 or not b[k]['open'] > 0:
        raise ValueError('no observed trade price')
    return k


def value(t, b, rates, i, j, size, bp):
    guard(t+j*M)
    if i >= j or size <= 0:
        raise ValueError('timing or capital')
    x, y = b[i]['open'], b[j]['open']
    q = size/x
    fees = q*(x+y)*bp/10000
    funding = -q*sum(b[k]['open']*rates[t+k*M] for k in range(i+1,j+1) if (t+k*M)%(480*M)==0)
    return q*(y-x)-fees+funding


def run(folder, ratesfile, paths):
    guard()
    checksum = hashlib.sha256()
    def read(path):
        guard()
        raw = path.read_bytes()
        checksum.update(hashlib.sha256(raw).digest())
        return raw.decode('utf-8-sig')
    rows = list(csv.DictReader(read(folder/'signals.csv').splitlines()))
    expected = {(r['rule'],int(r['bps'])):r for r in csv.DictReader(read(folder/'accounts.csv').splitlines()) if r['lag']=='0'}
    rates = {int(k):v for k,v in json.loads(read(ratesfile))['rates'].items()}
    guard(max(rates))
    times = [int(x['signal']) for x in rows]
    if len(times)!=123 or times!=sorted(set(times)):
        raise ValueError('unexpected signals')
    bars = {}
    for t in times:
        guard(t+720*M)
        b = json.loads(read(paths/f'{t}.json'))
        if [v['time'] for v in b]!=list(range(t,t+721*M,M)):
            raise ValueError('minute grid')
        bars[t] = b
    results = {}
    for name,key in RULES.items():
        by_cost = {}
        for bp in (7,14):
            cash,free = 1000.,0
            trades = []
            for t,row in zip(times,rows):
                if t+5*M < free:
                    continue
                b = bars[t]
                due = 240 if name=='Control' else int(row[key])
                if due not in (240,300,360,420,480) or at(b,5)!=5:
                    raise ValueError('reference execution')
                j = at(b,due)
                size = min(cash,1000.)
                net = value(t,b,rates,5,j,size,bp)
                trades.append((t,due,size,net))
                free = t+j*M
                cash += net
            ref = expected[key,bp]
            if len(trades)!=int(ref['n']) or not math.isclose(cash-1000,float(ref['net']),abs_tol=1e-6,rel_tol=0):
                raise ValueError((key,bp,'M19.78 mismatch'))
            by_cost[str(bp)] = dict(trades=len(trades),net_usdt=round(cash-1000,6),
                                   wins=sum(x[3]>0 for x in trades),fees_usdt=float(ref['fees']),
                                   funding_usdt=float(ref['funding']))
            if bp==7:
                reference = trades
        changes = {}
        # Independent paired stress. Preserve selected signals, decision minute and entry budget.
        # No rebalancing, no new eligibility and no adjustment of decision thresholds.
        for side in ('entry','exit'):
            for lag in (1,2,5):
                delta = []
                delayed_for_volume = 0
                for t,due,size,net in reference:
                    b = bars[t]
                    start = 5+(lag if side=='entry' else 0)
                    end = due+(lag if side=='exit' else 0)
                    i,j = at(b,start),at(b,end)
                    delayed_for_volume += int(i!=start or j!=end)
                    delta.append(value(t,b,rates,i,j,size,7)-net)
                changes[f'{side}_plus_{lag}m'] = dict(delta_usdt=round(sum(delta),6),
                    median_usdt=round(median(delta),6),worse=sum(x < -1e-8 for x in delta),
                    extra_wait_zero_volume=delayed_for_volume)
        results[name] = dict(rule=key,per_side_bp=by_cost,fixed_cohort=changes)
    return dict(reference='M19.78',first_signal_ms=times[0],last_signal_ms=times[-1],
                signals=len(times),input_digest=checksum.hexdigest(),
                scope='OKX ALGO, minute opens with volume, slippage included in bp. Fixed-cohort changes are paired timing stress, not paper fills or tradable account returns.',
                accounts=results)


if __name__=='__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:])),indent=2,allow_nan=False))
