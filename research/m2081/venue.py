"""M20.90. Independent paired venue control on the M19 inputs. Offline only."""
import csv
from collections import defaultdict
from datetime import datetime, timezone
from hashlib import sha256
import json
from math import fsum,isclose,log
from pathlib import Path
import sys

START, FIRST, END = 1704067200000,1706486400000,1796083200000
DAY, Q = 86400000,900000
CONTROL = 'abc9b726a12399b32ab9e2b3eb0353ac1fc70ca72920f541f942f075f3f6e8e0'


def refs(path):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=CONTROL:
        raise ValueError('M19 controls changed')
    return {(v,bp):r[-1] for v,p,bp,*r in json.loads(raw)
            if (v,p) in {('early','2022-23'),('OKX','2024-26'),('Binance','2024-26')}}


def regimes(root):
    import numpy as np
    from phase130 import phase
    n=(END-START)//Q
    changes=[]
    for asset in ('BTC','ETH'):
        with np.load(root/'m193'/(asset+'_perp.npz'),allow_pickle=False) as data:
            if not np.array_equal(data['time'][:n],np.arange(START,END,Q)):
                raise ValueError('calendar')
            changes.append([log(float(c)/float(o)) for o,c in
                            zip(data['open'][:n:96],data['close'][95:n:96],strict=True)])
    return {t:phase(*(s[i-28:i] for s in changes))[0]
            for i,t in enumerate(range(START,END,DAY)) if i>=28}


def price_again(trades,markets):
    result=[]
    for a,b,_,_,coin in trades:
        if not (FIRST<=a<b<END and a%DAY==Q and b-a==DAY):
            raise ValueError('signal outside shared window')
        from bridge190 import trade
        result.append(trade(coin,a-Q,*markets[coin][1:]))
    return result


def same(rows,reference):
    for (t,p),(u,q) in zip(rows,reference,strict=True):
        if t!=u or not isclose(p,q,abs_tol=1e-7,rel_tol=0):
            raise ValueError('unreconciled M19 close')


def score(rows):
    by=defaultdict(list)
    for t,p in rows:
        d=datetime.fromtimestamp(t/1000,timezone.utc).date()
        by[d.isocalendar()[:2]].append(p)
    net=fsum(p for t,p in rows)
    top=sorted((fsum(x) for x in by.values()), reverse=True)[:5]
    return net,net-fsum(x for x in top if x>0)


def run(root,detail):
    import bridge190 as b
    from study185 import route
    from engine import inputs,simulate
    from unittest.mock import patch
    ref=refs(root/'controls205.json')
    slow=regimes(root)
    markets={s:b.market(root,s) for s in b.NAMES}
    with patch.object(b,'market',lambda root,s:markets[s]):
        long,side=b.signals(root,slow)
    # Rule 183 only uses the 28-day regime.
    native=route(dict(long=long,sideways=side),slow,slow,183)
    for era,bp,algo,original,changes in inputs(detail):
        if era!='OKX':
            continue
        overlap=len({(r[0],r[4]) for r in native}&{(r[0],r[4]) for r in original})
        records={}
        for name,candidates in [('OKX',original),('Binance_fixed',price_again(original,markets)),
                                ('Binance',native)]:
            sales,_=simulate(era,bp,algo,candidates,changes,'fixed')
            rows=[(r['exit'],r['pnl']) for r in sales if r['base']=='183_half']
            if name!='Binance_fixed':
                same(rows,ref[name,bp])
            records[name]=(len(candidates),len(rows),*score(rows))
        early=score(ref['early',bp])[0]
        for name,(signals,bookings,net,ex5) in records.items():
            yield [bp,name,signals,overlap,bookings,*[round(x,6) for x in
                (net,ex5,net-records['OKX'][2],early,net-early)]]


if __name__=='__main__':
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('bp venue long_signals shared_long_signals sale_rows net ex5weeks delta_vs_OKX early_net delta_vs_early'.split())
    out.writerows(run(*map(Path,sys.argv[1:])))
