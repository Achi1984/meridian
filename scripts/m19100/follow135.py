"""Exploratory #2704. Compare delayed exits on identical open positions."""
import math
import json,csv
from cadence import schedule
from history import value
import sys
from pathlib import Path
from features135 import forward
from history import guard,M
from portfolio120 import write
from research135 import iso
from switch130 import BEGIN,END,simulate
from phase130 import phases
from filters125 import cases,flags
from weeks import prepare


def run(root):
    guard(END)
    items=prepare(root/'m198out',root/'m194/ALGO_bars.json',root/'m195/paths')
    signals=cases(root)
    with (root/'m198out/signals.csv').open() as source:
        grid=[int(r['signal']) for r in csv.DictReader(source)]
    rates={int(k):v for k,v in json.loads((root/'m194/ALGO_bars.json').read_bytes())['rates'].items()}
    guard(max(rates))
    longs=[(t+5*M,end,unit[7]/p,unit[14]/p,p,True)
           for t,p,_,end,unit in items['Adaptive'] if BEGIN<=t<END and flags(*signals[t])[2]]
    trades,audit=simulate(longs,[],phases(root),14,'adaptive')
    if len(trades)!=30 or not math.isclose(sum(v for _,v in trades),130.386258,abs_tol=1e-6):
        raise ValueError('baseline')
    after=forward([r['entry']-5*M for r in audit],root)
    out=[]
    for r in audit:
        t=r['entry']-5*M
        bars=json.loads((root/f'm195/paths/{t}.json').read_bytes())
        _,lag=schedule(t,240,grid,[b['volume'] for b in bars[240:247]])
        if lag is None:
            raise ValueError('missing price')
        end=t+(240+lag)*M
        if not t+240*M<=end<=t+246*M or end>r['exit']:
            raise ValueError('time')
        fixed=value(t,bars,rates,5,240+lag,r['notional'],14)
        delta=r['pnl']-fixed
        if end==r['exit'] and abs(delta)>1e-7:
            raise ValueError('reconciliation')
        out.append(dict(signal=iso(t),phase=r['phase'],both_up=after[t][1],
                        extended=end<r['exit'],fixed_exit=iso(end),adaptive_exit=iso(r['exit']),
                        fixed=fixed,adaptive=r['pnl'],delta=delta))
    return out


if __name__=='__main__':
    write('follow135.csv',run(Path(sys.argv[1])))
