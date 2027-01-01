"""SA66–70. Offline analysis of closed trades. No order placement or optimization.

Read exits.csv from 4dd2d4d6ff9054db0f3be5935761d485cd869bf5:research/ts51/data/.
fib66.json contains only fields needed from two public snapshots, pinned by SHA.
ALGO uses a 7 bp all-in model per side. Fib uses signed demo fee amounts.
The fee-only stress for Fib cannot double unobservable slippage embedded in fills.
"""
import csv
from decimal import Decimal as D
from hashlib import sha256
import json
from pathlib import Path

PINS = {'fib66.json':'4aafc1fcf4841add44de701b0d259e18e99d437803a8cd4bf0d5f041c8e65f77',
        'exits.csv':'08aacc011cd93e7a39089e240f2a50c62a2453c836ee959d89a1558cf7c7b507'}


def measure(rows):
    # Rows are (unique key, gross, signed funding income, positive cost, reported net).
    if len(rows) <= 3 or len({r[0] for r in rows}) != len(rows):
        raise ValueError('duplicate or insufficient trades')
    for _,g,f,c,n in rows:
        if not all(v.is_finite() for v in (g,f,c,n)) or c<0 or abs(g+f-c-n)>D('1e-10'):
            raise ValueError('ledger discrepancy')
    gross,funding,cost = [sum(r[i] for r in rows) for i in (1,2,3)]
    result=dict(closed=len(rows),gross=float(gross),funding_income=float(funding),
                recorded_cost=float(cost))
    for k in (1,2):
        nets=sorted(g+f-k*c for _,g,f,c,n in rows)
        result[f'cost_{k}x']=dict(net=float(sum(nets)),positive=sum(n>0 for n in nets),
                                   excluding_best_3=float(sum(nets[:-3])))
    return result


def demo(data):
    all_rows=data['demo']
    if data['frame']!='15m' or len(set(r['bar'] for r in all_rows))!=len(all_rows):
        raise ValueError('ambiguous setup')
    rows=[]
    for r in all_rows:
        if r['state']=='unfilled':
            if 'demoNetUSDC' in r or 'entryFillAt' in r:
                raise ValueError('inconsistent unfilled trade')
            continue
        if r['state']!='closed' or not r['bar']<=r['entryFillAt']<=r['exitFillAt']<=data['asOf']:
            raise ValueError('unresolved or invalid trade')
        gross=D(r['grossUSDC'])
        # All recorded demo fills reconcile to 0.0001 BTC in this snapshot.
        side={'buy':1,'sell':-1}[r['side']]
        if gross!=side*D('.0001')*(D(r['exit'])-D(r['fill'])):
            raise ValueError('fill reconciliation')
        rows.append((r['bar'],gross,D(r['fundingUSDC']),-D(r['entryFeeUSDC'])-D(r['exitFeeUSDC']),
                     D(r['demoNetUSDC'])))
    return dict(**measure(rows),unfilled=len(all_rows)-len(rows),as_of_ms=data['asOf'],
                stress_scope='recorded demo fees only, fills and signed funding unchanged',
                actual_live_net=None)


def report():
    for f,h in PINS.items():
        if sha256(Path(f).read_bytes()).hexdigest()!=h:
            raise ValueError('input changed: '+f)
    data=json.loads(Path('fib66.json').read_text())
    a=data['algo']
    with open('exits.csv') as fh:
        rows=[(r['source'],D(r['gross']),-D(r['funding_paid']),D(r['entry_fee'])+D(r['exit_fee']),D(r['net']))
              for r in csv.DictReader(fh) if r['strategy_id']=='algo-120/V12.61']
    algo=measure(rows)
    if (a['version']!='V12.61' or a['mode']!='paper' or a['position'] is not None
            or a['closed']!=len(rows) or abs(algo['cost_1x']['net']-a['net'])>1e-8):
        raise ValueError('model snapshot mismatch')
    algo.update(as_of_ms=a['observed_until'],stress_scope='7 to 14 bp per side, unchanged funding',
                actual_live_net=None)
    return {'ALGO120_paper_USDT':algo,'BTC_Fib_15m_demo_USDC':demo(data['fib'])}


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
