"""Audit pre-cohort candidates; never insert them into the frozen signal stream."""
import csv
import json
from pathlib import Path
from statistics import median
import numpy as np
from history import guard,M
from portfolio120 import write
from datetime import datetime,timezone


def run(root):
    guard()
    d=root/'m194'
    data=json.loads((d/'ALGO_bars.json').read_bytes())
    rates={int(t) for t in data['rates']}
    b=data['bars']
    guard(max(max(rates),b[-1]['time']+15*M))
    with (root/'m198out/signals.csv').open(encoding='utf-8-sig') as source:
        frozen={int(r['signal']) for r in csv.DictReader(source)}
    grid=np.array([r['time'] for r in b])
    valid=np.ones(len(b),dtype=bool)
    for name in ('spot','perp'):
        with np.load(d/f'ALGO_{name}.npz',allow_pickle=False) as src:
            if not np.array_equal(grid,src['time']):
                raise ValueError('grid mismatch')
            v,buy=src['volume'],src['buy']
            valid&=(v>0)&((buy<=v*.5) if name=='spot' else (buy>v*.5))
    v=[x['volume'] for x in b]
    out=[]
    for i in range(100,len(b)-32):
        p=b[i-1]
        t=b[i]['time']
        if t>=1704067200000:
            break
        if not (valid[i-1] and p['high']>=1.02*b[i-4]['open'] and p['close']<p['open']
                and p['close']<=.995*p['high'] and v[i-1]>=1.5*median(v[i-97:i-1])):
            continue
        out.append(dict(signal=t,utc=datetime.fromtimestamp(t/1000,timezone.utc).isoformat(),
                        frozen=t in frozen,minute_path=(root/f'm195/paths/{t}.json').exists(),
                        funding_8h=all(r['time'] in rates for r in b[i+1:i+33] if r['time']%(480*M)==0)))
    if {r['signal'] for r in out if r['frozen']}!={t for t in frozen if t<1704067200000}:
        raise ValueError('unmatched cohort')
    write('coverage170.csv',out)


if __name__=='__main__':
    import sys
    run(Path(sys.argv[1]))
