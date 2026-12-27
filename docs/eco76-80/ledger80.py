"""Reconstruct closed cash flows and simultaneous realized drawdowns."""
from decimal import Decimal as D
from collections import defaultdict
import json

def ledger(root,b,fees,check,near):
    branch=b['branch']
    bycoin=defaultdict(lambda:D(0))
    times=defaultdict(lambda:D(0))
    seen=set()
    cost=paid=D(0)
    for path in sorted((root/'raw80'/branch).glob('*.json')):
        for e in json.loads(path.read_bytes(),parse_float=D):
            if e['action']!='exit':continue
            if b['family']=='maker':
                p=e['position']
                t=e['at']
                entry=p['at']
                a=p['amount']
                x=p['qty']*p['mark']
                fee=a*D('.0002')+x*D('.0007')
                check(near(fee,e['cost']) and near(a,p['qty']*p['entry']),'maker cost')
                funding=p['funding']
            else:
                t=e['exit_time']
                entry=e['at']
                a=e['amount'] if 'amount' in e else e['entry']*e['qty']
                x=a*e['price']/e['entry']
                fee=(x+a)*D('.0007')
                check(near(fee,e['cost'] if 'cost' in e else e['entry_fee']+e['exit_fee']),'fee')
                funding=e['funding']
            coin=e.get('coin',branch.split('-')[1].upper())
            key=(coin,entry)
            check(b['start_ms']<=entry<t<=b['observed_ms'] and key not in seen,'exit time')
            seen.add(key)
            net=x-a-fee-funding
            check(near(net,e['net']),'reconstructed net')
            times[t]+=net
            bycoin[coin]+=net
            cost+=fee
            paid+=funding
    check(len(seen)==b['closed'] and near(cost,fees) and near(sum(times.values()),b['realized_net_usdt']),'journal '+branch)
    equity=peak=D(b['initial_usdt'])
    dd=D(0)
    for t in sorted(times):
        equity+=times[t]
        peak=max(peak,equity)
        dd=max(dd,100*(peak-equity)/peak)
    return dict(bycoin=dict(sorted(bycoin.items())),closed_dd=dd,paid=paid,closed_fees=cost)
