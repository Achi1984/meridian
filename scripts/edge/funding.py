"""Read-only BTC Short compound audit. Frozen public V12.149 data, no ledger updates."""
import json
import math
from pathlib import Path

HOUR = 3600000
SYMBOL = 'BTC-USDT-SWAP'
SLIP = .0003
FEE = .0005


def require(condition):
    if not condition:
        raise ValueError('BTC ledger or funding evidence inconsistent')


def reconcile(data):
    proof = data['proof']
    require(data['instrument'] == proof['instrument'] == SYMBOL)
    require(proof['observed'] <= data['asof'] < 1798761600000)
    require(len(data['trades']) == 12)
    repairs = []
    base, stress, fees, funding = [], [], [], []
    last = 0
    for start, end, entry, exit_, fee, booked, net, gaps in data['trades']:
        require(last < start <= end <= data['asof'] and min(entry,exit_,fee)>0)
        last = end
        qty = fee / (FEE * (entry + exit_))
        require(math.isclose(qty * (entry - exit_) - fee + booked, net, abs_tol=1e-8))
        require(isinstance(gaps,list))
        if gaps:
            grid = 8*HOUR
            lo, hi = start//grid*grid, (end//grid+1)*grid
            require(hi + HOUR <= proof['observed'])
            require([t for t,r in proof['rates']] == list(range(lo,hi+1,grid)))
            require([t for t,p in proof['opens']] == list(range(start,end+1,HOUR)))
            require(all(abs(r)<1 for t,r in proof['rates']))
            require(all(0<p<math.inf for t,p in proof['opens']))
            prices = dict(proof['opens'])
            require(math.isclose(prices[start]*(1-SLIP), entry, abs_tol=1e-8))
            require(sorted(gaps)==sorted(set(gaps)) and all(g in prices and g>start for g in gaps))
            due = {t:qty*prices[t]*r for t,r in proof['rates'] if start<t<=end}
            require(not set(due).intersection(gaps))
            require(math.isclose(math.fsum(due.values()),booked,abs_tol=1e-8))
            repairs.append(dict(start=start,end=end,gaps=gaps,due=due,adjustment=0))
        base.append(net)
        fees.append(fee)
        funding.append(booked)
        sell = entry/(1-SLIP)*(1-2*SLIP)
        buy = exit_/(1+SLIP)*(1+2*SLIP)
        stress.append(qty*(sell-buy-2*FEE*(sell+buy))+booked)
    require(len(repairs)==1)
    return dict(status='RECONCILED_PAPER',repairs=repairs,asof=data['asof'],
                trades=len(base),fees=sum(fees),funding=sum(funding),
                net=sum(base),double_fees=sum(base)-sum(fees),
                double_execution=sum(stress),without5=sum(sorted(base)[:-5]),
                double_execution_without5=sum(sorted(stress)[:-5]))


if __name__ == '__main__':
    print(json.dumps(reconcile(json.loads(Path(__file__).with_name('btc.json').read_text())),indent=2))
