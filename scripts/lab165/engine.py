"""V12.161–164. One isolated short paper account. Uses verified Lab160 panels.

Maker fills are conditional scenarios, not measurements of exchange queue
priority. Cancel unfilled orders at the end of the first quarter-hour.
Stress keeps the same executions and quantities and doubles fees and slip.
"""
from math import fsum, isclose
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from lab160 import shorts

model=shorts.short.model
HOUR=model.HOUR
FEE=model.FEE
SLIP=model.SLIP
PASSIVE=.0002
OFFSET=.0005


def _execution(maker,previous,o,stop,first_high):
    if not maker:
        return True,o
    limit=previous*(1+OFFSET)
    if not o<limit<stop:
        return False,None
    # In the conservative scenario require another 5bp penetration, but
    # never discard a stop-out after trading through the posted price.
    penetrated=first_high>limit*(1+(OFFSET if maker==2 else 0))
    return True,limit if penetrated or first_high>=stop else None


def _mark(p,raw_exit):
    q=p['qty']
    a=p['entry']
    b=raw_exit*(1+SLIP)
    fee=FEE*(a+b) if not p['maker'] else PASSIVE*a+FEE*b
    cash=p['cash']
    # V148 computes ledger attribution separately from the account mark.
    mark=q*((a-b)-fee+cash)
    paid=q*fee if p['maker'] else q*(a+b)*FEE
    net=q*(a-b)-paid+q*cash
    x=p['raw'] if p['maker'] else p['raw']*(1-2*SLIP)
    y=raw_exit*(1+2*SLIP)
    stressed=q*(x-y)-q*(x+y)*2*FEE+q*cash
    if p['maker']:
        stressed=q*(x-y)-q*(x*PASSIVE+y*FEE)*2+q*cash
    slip=raw_exit if p['maker'] else p['raw']+raw_exit
    return dict(net=net,mark=mark,stress=stressed,fees=paid,slippage=q*slip*SLIP,funding=q*cash)


def _ratchet(p,history,t,adaptive,net):
    level=model.trail(history,t,-1)
    if adaptive and (p['winner'] or net>=p['risk']):
        p['winner']=True
        low=min(history[u][2] for u in range(t-21*HOUR,t+HOUR,HOUR))
        level+=(level-low)/3  # low + 4 ATR instead of low + 3 ATR
    p['stop']=min(p['stop'],level)  # effective from next open only


def run(bars,rates,start,end,allowed,maker=0,adaptive=False):
    if (type(start)!=int or type(end)!=int or start%HOUR or end%HOUR or start>=end
            or type(maker)!=int or maker not in (0,1,2) or type(adaptive)!=bool):
        raise ValueError('invalid short arm')
    first=start-model.WARMUP*HOUR
    history=shorts.short._hourly(bars,first,end)
    shorts._check_panel(rates,first,end)
    highs={b['time']:b['high'] for b in bars if start<=b['time']<end and b['time']%HOUR==0}
    balance=equity=peak=1000.
    dd=0.
    curve=[]
    trades=[]
    p=None
    attempts=posted=fills=closed=0
    for t in range(start,end,HOUR):
        o,h,_,c=history[t]
        if p:
            p['cash']+=o*rates.get(t,0.)
        elif t in allowed and balance>0:
            stop,_=model.setup(history,t,-1)
            if stop is not None and o<stop:
                attempts+=1
                sent,raw=_execution(maker,history[t-HOUR][3],o,stop,highs[t])
                posted+=int(sent)
                if raw is not None:
                    fills+=1
                    entry=raw if maker else raw*(1-SLIP)
                    exit_fill=stop*(1+SLIP)
                    fee=PASSIVE*entry+FEE*exit_fill if maker else FEE*(entry+exit_fill)
                    unit=exit_fill-entry+fee
                    qty=min(balance*.005/unit,balance/entry)
                    p=dict(entry=entry,raw=raw,stop=stop,qty=qty,cash=0.,
                           risk=qty*unit,winner=False,maker=maker)
        if p:
            hit=h>=p['stop']
            row=_mark(p,max(o,p['stop']) if hit else c)
            equity=balance+row['mark']
            if hit or t+HOUR==end:
                trades.append(row)
            if hit:
                closed+=1
                balance=equity
                p=None
            else:
                _ratchet(p,history,t,adaptive,row['net'])
        peak=max(peak,equity)
        dd=max(dd,1-equity/peak)
        curve.append(equity-1000.)
    totals={k:fsum(row[k] for row in trades) for k in ('net','stress','fees','slippage','funding')}
    if not isclose(totals['net'],curve[-1],abs_tol=1e-8,rel_tol=0) or fills!=closed+int(bool(p)):
        raise ValueError('short account reconciliation failed')
    best=sorted((r['net'] for r in trades[:closed] if r['net']>0),reverse=True)[:3]
    return dict(**totals,closed=closed,open=int(bool(p)),top3=best,without3=totals['net']-fsum(best),
                curve=curve,attempts=attempts,posted=posted,fills=fills,dd=100*dd,realized=balance-1000.)
