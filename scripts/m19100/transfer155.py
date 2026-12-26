"""Frozen five-market signals before occupancy, delayed one bar at every exit."""
from hashlib import sha256
import json
import math
from pathlib import Path

from history import guard, M
from switch130 import BEGIN
from transfer120 import signals, quotes, duration, PANELS, AUX, END, SYMBOLS

CHECKS = (60,120,180)


def trigger(bars,i,price,oi,k):
    if k not in CHECKS:
        raise ValueError('horizon')
    at = bars[i]['time']+k*M
    guard(at)
    older,newer = (float(oi.get(at-d*M) or 'nan') for d in (35,5))
    if not all(0<x<math.inf for x in (older,newer)):
        return None
    j = i+k//15
    prior = math.fsum(b['volume'] for b in bars[j-4:j-2])
    recent = math.fsum(b['volume'] for b in bars[j-2:j])
    return newer<older and recent<prior and bars[j-1]['close']>price


def net(bars,i,price,rates,k):
    end = bars[i]['time']+(k+15)*M
    guard(end)
    j = i+k//15+1
    if j>=len(bars) or bars[j]['time']!=end or not bars[j]['volume']>0:
        raise ValueError('unpriced exit')
    sell = bars[j]['open']
    funding = math.fsum(b['open']*rates.get(b['time'],0.) for b in bars[i+1:j+1])
    return {bp:(sell-price-funding-(price+sell)*bp/10000)/price for bp in (7,14)}


def panel(root=Path('/tmp')):
    guard(END)
    root = Path(root)
    rows,sources,digest = [],{},sha256()
    for coin in SYMBOLS:
        folder = root/('m193' if coin=='ETH' else 'm195transfer')
        bars,rates,indices = signals(folder,coin,digest)
        cache = {}
        raw = [(i,*quotes(root/'m199transfer',coin,bars[i]['time'],sources,cache)) for i in indices]
        oi = {}
        for data in cache.values():
            if oi.keys() & data.keys():
                raise ValueError('duplicate OI')
            oi.update(data)
        for i,price,rising in raw:
            t = bars[i]['time']
            if not BEGIN<=t<END:
                continue
            if not bars[i]['low']<=price<=bars[i]['high']:
                raise ValueError('invalid entry')
            hold = 15*duration(bars,i,price,rising,'Adaptive')
            checks = {k:trigger(bars,i,price,oi,k) for k in CHECKS}
            first = next((k for k in CHECKS if checks[k]),None)
            missing = sum(v is None for v in checks.values())
            returns = {(k,bp):r for k in (*CHECKS,hold)
                       for bp,r in net(bars,i,price,rates,k).items()}
            rows.append(dict(coin=coin,t=t,price=price,hold=hold,returns=returns,
                             first=first,missing=missing))
    if digest.hexdigest()!=PANELS or sha256(json.dumps(sorted(sources.items())).encode()).hexdigest()!=AUX:
        raise ValueError('archive mismatch')
    return sorted(rows,key=lambda r:(r['t'],r['coin']))
