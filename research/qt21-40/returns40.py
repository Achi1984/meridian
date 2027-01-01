"""Frozen QT01 curves only. No strategy search or order execution."""
from collections import defaultdict
from math import ceil, log
import numpy as np
import pandas as pd
from benchmark import cases
from trader import START,COST
from study import full, levels


def episode(values):
    x=levels(values)
    draw=1-x/np.maximum.accumulate(x)
    trough=int(draw.argmax())
    if not draw[trough]:
        return 0.,0,0,0
    peak=int(np.flatnonzero(x[:trough]==max(x[:trough]))[-1])
    recovered=np.flatnonzero(x[trough+1:]>=x[peak])
    return float(draw[trough]),peak,trough,(trough+1+int(recovered[0]) if recovered.size else None)


def stress(x, dates):
    dd,p,t,r=episode(x)
    if len(x)!=len(dates) or len(x)<=64:
        raise ValueError('bad calendar')
    # Omit the opening charge as a separate trading session.
    windows=x[64:]/x[1:-63]-1
    j=int(windows.argmin())
    return dict(peak=dates[p],low=dates[t],recovery=None if r is None else dates[r],
                fall_intervals=t-p,recovery_intervals=None if r is None else r-t,
                dd_pct=100*dd,windows=len(windows),negative=int(sum(windows<0)),
                worst63_pct=100*windows[j],window_start=dates[j+1],window_end=dates[j+64])


def tails(a,b):
    if not len(a) or len(a)!=len(b) or not np.isfinite([a,b]).all():
        raise ValueError('unpaired returns')
    k=ceil(len(a)/20)
    i,j=(np.argsort(v,kind='stable')[:k] for v in (a,b))
    return k,len(np.intersect1d(i,j)),float(np.mean(np.asarray(b)[i])),float(np.mean(np.asarray(a)[j]))


def sources(frame, nav, full_nav):
    # Before each new trade, yesterday's units earn today's close-to-close move.
    prices=frame.close.to_numpy()
    units=np.r_[0.,frame.units.to_numpy()[:-1]]
    before=nav[:-1]+units*np.diff(prices,prepend=prices[0])
    if not np.allclose(before-frame.fee,nav[1:],rtol=0,atol=1e-8):
        raise ValueError('fee identity')
    raw=log(prices[-1]/prices[0])
    exposure=np.log(before/nav[:-1]).sum()-raw
    charges=np.log(nav[1:]/before).sum()
    cost_full=log(full_nav[-1]/START)-raw
    total=log(nav[-1]/START)
    if abs(raw+exposure+charges-total)>1e-10:
        raise ValueError('attribution')
    return {k:100*v for k,v in dict(model=raw,exposure=exposure,charges=charges,
                total=total,full_cost=cost_full,vs_full=exposure+charges-cost_full).items()}


def analyze():
    groups=defaultdict(dict)
    decomp,loss,co=[],[],[]
    for (era,cost,lag,m),events in cases():
        key=dict(era=era,cost=cost,lag=lag)
        i=next(i for i,e in enumerate(events) if e['signal_date'])
        frame=pd.DataFrame(events[i:])
        dates=['initial']+frame.date.tolist()
        nav=np.r_[START,frame.equity]
        control,_=full(frame.close,COST[cost])
        decomp.append(dict(**key,name=m,**sources(frame,nav,control)))
        for kind,x in [('QT01',nav),('full',control)]:
            loss.append(dict(**key,name=m,kind=kind,**stress(x,dates)))
            groups[era,cost,lag,kind][m]=(dates,x[2:]/x[1:-1]-1)
    if len(groups)!=16:
        raise ValueError('missing scenarios')
    for (era,cost,lag,kind),d in groups.items():
        (da,a),(db,b)=d['RE134'],d['RE81']
        if da!=db:
            raise ValueError('asynchronous')
        k,n,ba,ab=tails(a,b)
        co.append(dict(era=era,cost=cost,lag=lag,kind=kind,days=len(a),tail=k,
                  common=n,overlap_pct=100*n/k,re81_on_re134_pct=100*ba,re134_on_re81_pct=100*ab))
    return [pd.DataFrame(rows) for rows in (decomp,loss,co)]


if __name__=='__main__':
    for name,frame in zip(['sources','stress','tails'],analyze()):
        frame.to_csv(name+'.csv',index=False,float_format='%.9f')
