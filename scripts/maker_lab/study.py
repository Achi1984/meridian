"""M-LS15..18, independent of the order-flow series. Closed UTC bars only."""
import json
import math
from pathlib import Path

from attribution import permits
from challengers import falling
from desk import classify, replay
from lab import COST, measure
from maker import _limit
from sample import DELAYS
from sweep import BAR, DAY, _check, _signals

HERE=Path(__file__).resolve().parent
START=1797811200000  # 21 Dec 2026 00:00 UTC
DEV=1792540800000


def signals(bars,start):
    mask=falling(bars,permits(bars,COST))
    orders={}
    for b,s in zip(bars[:-1],_signals(bars,'LS02')):
        t=b['time']
        if t+BAR>=start and mask.get(t):
            side,extreme=s
            orders[t+BAR]=(side,_limit(b['close'],COST['tick'],side),extreme-side*COST['tick'])
    return orders


def imbalance(book,side):
    """Directional top-five size share at arrival, independent of later tape."""
    bid=sum(q for p,q in book['bids'])
    ask=sum(q for p,q in book['asks'])
    return (bid if side==1 else ask) >= .55*(bid+ask)


def validate(orders,rows):
    books={d:{} for d in DELAYS}
    for r in rows:
        t,d=r['at'],r['delay_ms']
        if d not in books or t not in orders or t in books[d]:
            raise ValueError('unexpected or duplicate sample')
        side,limit,_=orders[t]
        if classify(r,t,side,limit,d)=='missing':
            raise ValueError('missing or inconsistent evidence')
        for key,best,sign in [('bids','bid',1),('asks','ask',-1)]:
            levels=r[key]
            if (len(levels)!=5 or levels[0][0]!=r[best]
                    or any(not math.isfinite(x) or x<=0 for pair in levels for x in pair)
                    or any(sign*(a[0]-b[0])<=0 for a,b in zip(levels,levels[1:]))):
                raise ValueError('bad depth')
        books[d][t]=r
    if any(b.keys()!=orders.keys() for b in books.values()):
        raise ValueError('incomplete paired grid')
    return books


def compare(bars,rates,start,rows,phase):
    _check(bars)
    orders=signals(bars,start)
    volumes={b['time']:b['volume'] for b in bars}
    if any(x.get('volume')!=volumes[x['at']] for x in rows):
        raise ValueError('volume reference mismatch')
    books=validate(orders,rows)
    window=[b for b in bars if b['time']>=start]
    if not window or window[0]['time']!=start or set(rates)!=set(range(bars[0]['time'],window[-1]['time']+BAR,32*BAR)):
        raise ValueError('window or funding gap')
    results={}
    cases=[('M-LS15',d) for d in DELAYS]+[('M-LS16',1000),('M-LS17',1000)]
    for name,d in cases:
        for factor in (1,2):
            key=f'{name}-{d}ms-x{factor}'
            r=replay(window,dict(COST,funding=rates),orders,books[d],factor,False,
                     delay=d,admit=imbalance if name=='M-LS16' else None,trailing=name=='M-LS17')
            if r['status']!='ok':
                raise ValueError('incomplete replay')
            r['variant']=key
            summary=measure(r,phase)
            summary.update(counts=r['counts'],attempts=r['attempts'],busy=r['busy'],fills=r['fills'],
                           delay_ms=d,cost_factor=factor)
            results[key]=dict(summary=summary,trades=r['trades'],decisions=r['decisions'])
    return results


def development(history):
    h=json.loads(Path(history).read_text())
    bars=h['bars'][:42*96]
    if len(bars)!=42*96 or bars[0]['time']!=DEV:
        raise ValueError('wrong development revision')
    rates={int(t):v for t,v in h['rates'].items() if DEV<=int(t)<DEV+42*DAY}
    rows=json.loads((HERE/'depth.json').read_text())['results']
    results=compare(bars,rates,DEV,rows,'development')
    # Regression against the original independent LS11 capture.
    original=json.loads((HERE.parent/'v12/ls11_evidence.json').read_text())['results']
    if [{k:v for k,v in x.items() if k not in ('delay_ms','volume')} for x in rows if x['delay_ms']==1000]!=original:
        raise ValueError('1s control book mismatch')
    for f,net in [(1,16.893543767382766),(2,7.301612628162502)]:
        control=results[f'M-LS15-1000ms-x{f}']['summary']
        if control['trades']!=12 or abs(control['net']-net)>1e-8:
            raise ValueError('1s control PnL mismatch')
    return results
