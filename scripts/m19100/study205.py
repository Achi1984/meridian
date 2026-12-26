"""M19.201–205, predeclared offline spot transfer. No parameter selection."""
import sys,math
from pathlib import Path
from statistics import median
import panel205 as panel
from panel205 import STEP,BLOCK,END
from history import guard
from study180 import PERIODS
from weeks import summarize,top5,weekly
from study145 import qualifies
from diagnostics195 import stats
from portfolio120 import write

EARLY=1643414400000
RESET=1672531200000
LATE=1704067200000
WINDOWS=[('2022-23',EARLY,LATE),('2022',EARLY,RESET),('2023',RESET,LATE)]+[
    (name,a,min(b,END)) for name,a,b in PERIODS]

def signals(bars):
    history=[]
    for t,(o,h,l,c) in sorted(bars.items()):
        guard(t+BLOCK)
        prev=history[-1] if history else c
        tr=max(prev,h)-min(prev,l)
        ema=c if not history else ema+2*(c-ema)/201
        atr=tr if not history else (13*atr+tr)/14
        entry=len(history)>=20 and c>max(history[-20:]) and c>ema
        history.append(c)
        channel=len(history)>=10 and c<=min(history[-10:])
        yield t+BLOCK,c,ema,atr,entry,channel

def simulate(events,opens,start,stop,bp,sized=True,brake=True,capital=1000.):
    guard(stop)
    if not start<stop<=END or bp not in (7,14) or capital not in (500,1000):
        raise ValueError('bounds')
    fee=bp/10000
    cash=peak=highwater=capital
    qty=dd=0.
    paused=below=False
    trades=[]
    terminal=stop-STEP
    def mark(equity):
        nonlocal highwater,dd
        highwater=max(highwater,equity)
        dd=max(dd,1-equity/highwater)
    def sell(t,reason):
        nonlocal cash,qty
        proceeds=qty*opens[t]*(1-fee)
        cash+=proceeds
        trades.append(dict(entry=entry,exit=t,buy=buy,sell=opens[t],reason=reason,
            notional=qty*buy,pnl=proceeds-paid))
        qty=0.
        mark(cash)
    warm=0
    for stamp,c,ema,atr,trigger,channel in events:
        if stamp<start:
            warm+=1
            continue
        if stamp+STEP>=terminal:
            break
        if warm<200:
            raise ValueError('warmup')
        t=stamp+STEP
        equity=cash+qty*c
        mark(equity)
        if paused:
            below=below or c<ema
            if below and c>ema:
                peak=cash
                paused=below=False
            else:
                continue
        peak=max(peak,equity)
        if qty:
            high=max(high,c)
            hit=brake and equity<=peak*.85
            if hit or channel or c<=high*.92:
                sell(t,'breaker' if hit else 'channel' if channel else 'trail')
                paused=hit
        elif trigger and atr>0:
            fraction=min(1.,.01*c/atr) if sized else 1.
            budget=min(capital,cash)
            notional=min(budget*fraction,budget/(1+fee))
            paid=notional*(1+fee)
            cash-=paid
            if cash < -1e-8:
                raise ValueError('leverage')
            entry,buy=t,opens[t]
            qty=notional/buy
            high=c
            mark(cash+notional)
    if qty:
        sell(terminal,'terminal')
    if abs(math.fsum(x['pnl'] for x in trades)+capital-cash)>1e-6:
        raise ValueError('ledger')
    return trades,100*dd

def realized(j):
    return [(x['exit'],x['pnl']) for x in j]

def report(rows):
    s=summarize(rows,())
    return dict(net=s['total'],ex5=s['own'],closed_dd=s['dd_pct'],weeks=s['weeks'])

def spot(root,check=None):
    results,detail,books=[],[],{}
    for symbol in panel.SYMBOLS:
        bars,opens=panel.build(root,symbol)
        events=list(signals(bars))
        if check:
            check(bars,events)
        for period,start,stop in WINDOWS:
            for bp in (7,14):
                for size,brake in ([(True,True),(False,True),(True,False),(False,False)]
                                   if symbol=='BTC' else [(True,True)]):
                    j,dd=simulate(events,opens,start,stop,bp,size,brake)
                    key=dict(symbol=symbol,period=period,bp=bp,atr=size,pause=brake)
                    results.append(dict(**key,n=len(j),marked_dd=dd,breakers=sum(x['reason']=='breaker' for x in j),
                        forced=sum(x['reason']=='terminal' for x in j),**report(realized(j))))
                    if size and brake:
                        books[symbol,period,bp]=realized(j)
                        if period in ('2022-23','2024-26'):
                            detail.extend(dict(**key,**x) for x in j)
                        if symbol=='BTC':
                            half,_=simulate(events,opens,start,stop,bp,capital=500)
                            if [(x['exit'],x['pnl']/2) for x in j]!=realized(half):
                                raise ValueError('BTC scaling')
                            books['half',period,bp]=realized(half)
    write('spot205.csv',results)
    for coin in panel.SYMBOLS:
        write('trades_'+coin+'205.csv',[r for r in detail if r['symbol']==coin])
    return books

def combine(books,controls):
    joint,portfolios=[],[]
    seen=set()
    for venue,period,bp,algo,rotation,a500,r500 in controls:
        if (venue,period,bp) in seen:
            raise ValueError('duplicate')
        seen.add((venue,period,bp))
        for ref,base,half in [('algo',algo,a500),('rotation',rotation,r500)]:
            k=dict(venue=venue,period=period,bp=bp,ref=ref)
            for s in panel.SYMBOLS:
                joint.append(dict(**k,symbol=s,**stats(base,books[s,period,bp])))
            combo=sorted(list(map(tuple,half))+books['half',period,bp])
            omit=top5(weekly(base))
            test=summarize(combo,omit)
            control=summarize(base,omit)
            portfolios.append(dict(**k,base=control['total'],base_ex5=control['own'],
                base_dd=control['dd_pct'],**report(combo),ex_base5=test['common'],
                passed=qualifies(test,control)))
    if len(seen)!=26:
        raise ValueError('controls')
    write('joint205.csv',joint)
    write('portfolio205.csv',portfolios)

if __name__=='__main__':
    import controls205
    root=Path(sys.argv[1])
    combine(spot(root),controls205.controls(root))
