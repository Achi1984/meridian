"""Reprice only the residual position after the M19.140 half sale."""
import csv
import json
from pathlib import Path

from exits140 import fill
from history import guard, value, M


def horizon(t,flags):
    """Stop at the first missing or negative A/C confirmation, 480 max."""
    for k in (240,300,360,420):
        ts = t+k*M
        guard(ts)
        a,_,c = flags.get(ts,(None,None,None))
        if not (a and c):
            return k
    guard(t+480*M)
    return 480


def extend(root,longs,changes,flags):
    guard()
    root = Path(root)
    with (root/'m198out/signals.csv').open(encoding='utf-8-sig') as source:
        grid = {int(r['signal']) for r in csv.DictReader(source)}
    guard(max(grid,default=0))
    rates = {int(k):v for k,v in json.loads((root/'m194/ALGO_bars.json').read_bytes())['rates'].items()}
    guard(max(rates,default=0))
    result = []
    for row in longs:
        entry,end,_,_,x,recovery = row
        guard(end)
        if not 0<=entry<end:
            raise ValueError('trade window')
        if (entry,'half',7) not in changes:
            result.append(row)
            continue
        t = entry-5*M
        guard(t+720*M)
        k = horizon(t,flags)
        bars = json.loads((root/f'm195/paths/{t}.json').read_bytes())
        j = fill(t,k,bars,grid)
        if x!=bars[5]['open'] or not x>0 or any(bars[n]['time']!=t+n*M for n in range(5,j+1)):
            raise ValueError('price path mismatch')
        returns = [value(t,bars,rates,5,j,x,bp)/x for bp in (7,14)]
        result.append((entry,t+j*M,*returns,x,recovery))
    return result
