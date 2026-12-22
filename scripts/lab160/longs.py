"""V12.156–158. Long reversal comparison on prevalidated settlements and candles.

Fixed threshold 1.5% vs V12.147 adaptive. Optional regime requires the
instrument's 24-hour return to be positive as of one hour before entry.
Both filters exclude the four 15-minute signal bars. Curves are cumulative
USDT after each complete UTC hour, marked with a hypothetical closing cost.
"""
from math import fsum, isfinite
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from lab150.threshold import BAR, CAPITAL, HOLD, adaptive, bounds, mark
from lab155 import study

HOUR=4*BAR
CUT=.015


def _signals(bars,begin,stop):
    groups={key:set() for key in ('fixed','regime','adaptive','both')}
    for i in range(begin,stop):
        # The adaptive lower bound cannot admit anything below 0.5%.
        if not study._signal(bars,i,.005):
            continue
        positive=bars[i-5]['close']>bars[i-101]['close']
        if study._signal(bars,i,CUT):
            groups['fixed'].add(i)
            if positive:
                groups['regime'].add(i)
        if study._signal(bars,i,adaptive(bars,i)):
            groups['adaptive'].add(i)
            if positive:
                groups['both'].add(i)
    return groups


def _account(bars,rates,begin,stop,hits):
    pos=None
    realized=fees=funding=dd=0.
    peak=CAPITAL
    profits=[]
    curve=[]
    stress_curve=[]
    for i in range(begin,stop):
        b=bars[i]
        t,price=b['time'],b['open']
        if pos:
            cash=-pos['qty']*price*rates.get(t,0.)
            funding+=cash
            pos['funding']+=cash
            if t==pos['at']+HOLD:
                profit,fee=mark(pos,price)
                realized+=profit
                fees+=fee
                profits.append(profit)
                pos=None
        if not pos and i in hits and CAPITAL+realized>0:
            pos=dict(at=t,entry=price,qty=min(CAPITAL,CAPITAL+realized)/price,funding=0.)
        unrealized,reserve=mark(pos,b['close']) if pos else (0.,0.)
        net=realized+unrealized
        costs=fees+reserve
        equity=CAPITAL+net
        if not all(map(isfinite,(equity,net-costs,funding))):
            raise ValueError('nonfinite long account')
        peak=max(peak,equity)
        dd=max(dd,100*(1-equity/peak))
        if (t+BAR)%HOUR==0:
            curve.append(net)
            stress_curve.append(net-costs)
    best=sorted((x for x in profits if x>0),reverse=True)[:3]
    return dict(net=net,stress=net-costs,fees=costs,funding=funding,dd=dd,
                realized=realized,closed=len(profits),open=int(pos is not None),
                signals=len(hits),top3=best,without3=net-fsum(best),curve=curve,stress_curve=stress_curve)


def run(bars,rates,start,end):
    begin,stop=bounds(bars,rates,start,end)
    if start%HOUR or end%HOUR:
        raise ValueError('expected complete UTC hours')
    results={k:_account(bars,rates,begin,stop,hits)
             for k,hits in _signals(bars,begin,stop).items()}
    reference=study.run(bars,rates,start,end,CUT)
    for field,value in results['fixed'].items():
        if field not in ('curve','stress_curve','top3') and reference[field]!=value:
            raise ValueError(f'V12.155 baseline mismatch: {field}')
    return results
