"""V12.154/155. Closed-bar trailing alternative and ex-post deletion diagnostics.

Use a verified market archive with a complete realized funding schedule.
Deletion is a concentration test, never a forward trading rule. Keep entry
times fixed, including for the capital-resized replay. No replacement trades.
"""
from math import fsum, isfinite
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from lab150.threshold import BAR, CAPITAL, FEE, HOLD, bounds, mark


def _signal(bars,i,cut):
    b = bars[i-1]
    return (b['high'] >= (1+cut)*bars[i-4]['open']
            and b['close'] < b['open'] and b['close'] <= .995*b['high']
            and b['volume'] >= 1.5*median(x['volume'] for x in bars[i-97:i-1]))


def _ratchet(pos,bars,i):
    # A stop calculated from this close can only execute on a subsequent bar.
    pos['best'] = max(pos['best'],bars[i]['close'])
    if pos['best'] < pos['entry']*1.01:
        return
    ranges = []
    for j in range(i-13,i+1):
        previous = bars[j-1]['close']
        ranges.append(max(previous,bars[j]['high']) - min(previous,bars[j]['low']))
    flat = (pos['entry']*(1+FEE) - pos['funding']/pos['qty'])/(1-FEE)
    pos['stop'] = max(pos['stop'],flat,pos['best']-2*fsum(ranges)/14)


def _simulate(bars,rates,begin,end,signals,trail):
    peak, pos = CAPITAL, None
    paid = realized = funding = dd = 0.
    trades=[]
    for i in range(begin,end):
        b=bars[i]
        t,price=b['time'],b['open']
        intrabar_exit=False
        if pos:
            change=-pos['qty']*price*rates.get(t,0.)
            funding+=change
            pos['funding']+=change
            timed=t==pos['at']+HOLD
            if timed or (trail and b['low']<=pos['stop']):
                fill=price if timed else min(price,pos['stop'])
                profit,fee=mark(pos,fill)
                paid+=fee
                realized+=profit
                trades.append(dict(at=pos['at'],exit_time=t,net=profit,fees=fee,
                                   stress=profit-fee,funding=pos['funding'],
                                   reason='time' if timed else 'trail'))
                pos=None
                # A trailing exit cannot backdate a new entry to the same open.
                intrabar_exit=not timed
        if not pos and not intrabar_exit and i in signals and CAPITAL+realized>0:
            pos=dict(at=t,entry=price,qty=min(CAPITAL,CAPITAL+realized)/price,
                     best=price,stop=0.,funding=0.)
        if pos and trail:
            _ratchet(pos,bars,i)
        unrealized,reserve=mark(pos,b['close']) if pos else (0.,0.)
        net,fees=realized+unrealized,paid+reserve
        equity=CAPITAL+net
        if not all(isfinite(x) for x in (equity,fees,funding,net-fees)):
            raise ValueError('nonfinite account')
        peak=max(peak,equity)
        dd=max(dd,100*(1-equity/peak))
    return dict(net=net,stress=net-fees,closed=len(trades),open=int(pos is not None),
                fees=fees,funding=funding,dd=dd,realized=realized,
                wins=sum(t['net']>0 for t in trades),
                trailing_exits=sum(t['reason']=='trail' for t in trades)), trades, pos


def run(bars,rates,start,end,cut,trail=False):
    """Half-open UTC millisecond interval. Cut is fractional. Amounts are USDT."""
    if type(trail) is not bool or type(cut) not in (int,float) or not 0<cut<1:
        raise ValueError('invalid study parameters')
    begin,stop=bounds(bars,rates,start,end)
    signals={i for i in range(begin,stop) if _signal(bars,i,cut)}
    result,trades,pos=_simulate(bars,rates,begin,stop,signals,trail)
    removed=sorted((t for t in trades if t['net']>0),key=lambda t:-t['net'])[:3]
    deleted={t['at'] for t in removed}
    retained={t['at'] for t in trades if t['at'] not in deleted}
    if pos:
        retained.add(pos['at'])
    keep={(t-bars[0]['time'])//BAR for t in retained}
    resized,_,_=_simulate(bars,rates,begin,stop,keep,trail)
    result.update(signals=len(signals),removed=removed,
                  without3=result['net']-fsum(t['net'] for t in removed),
                  stress_without3=result['stress']-fsum(t['stress'] for t in removed),
                  resized_without3=resized['net'],resized_stress_without3=resized['stress'])
    return result
