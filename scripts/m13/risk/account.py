"""One chronological synthetic cross-margin account per scenario."""
from dataclasses import dataclass
from datetime import date,timedelta,datetime,timezone
from collections import defaultdict,Counter
import numpy as np
from wall import size,corr,breach,Guard

@dataclass
class Position:
    signal: object
    start: int
    end: int
    exposure: float
    risk: float
    ratios: np.ndarray
    pnl: np.ndarray
    reason: str
    partial: int | None = None

def simulate(signals,daily,rule,weighted,bp,selector=None,exits=None):
    fee=bp/10000
    guard=Guard()
    bytime=defaultdict(list)
    for s in signals: bytime[s.day.toordinal()*1440].append(s)
    cash=peak=opening=1000.
    dd=margin_max=0.
    closed=[]; live=[]; blocks=Counter()
    daily_halts=liquidations=max_open=0
    halted=False
    def close(p,t,reason,extra=0.):
        nonlocal cash
        j=t-p.start
        value=p.pnl[j]-extra*p.ratios[j]*p.exposure
        cash+=value
        exit_ratio=p.ratios[j]
        carry=p.signal.funding[j]
        part=p.partial if p.partial is not None and p.partial<=j else None
        if part is not None:
            exit_ratio+=.5*p.signal.price[part]
            carry=.5*(carry+p.signal.funding[part])
        closed.append(dict(day=p.signal.day,coin=p.signal.coin,minutes=j,reason=reason,
            amount=p.exposure,planned=p.risk,net=value,fees=fee*p.exposure*(1+exit_ratio),
            funding=carry*p.exposure,penalty=extra*p.ratios[j]*p.exposure))
        if exits is not None:
            closed[-1].update(partial=part,exit_ratio=exit_ratio)
    for midnight in range(min(bytime),max(bytime)+7201,1440):
        batch=sorted(bytime.get(midnight,[]),key=lambda x:x.coin)
        if halted:
            blocks['halted_entries']+=len(batch)
            continue
        if selector is not None:
            batch=selector(batch,blocks)
        opening=cash+sum(p.pnl[midnight-p.start] for p in live)
        for s in batch:
            if len(live)>=3:
                blocks['capacity']+=1
                continue
            if weighted and not s.depth>0:
                blocks['depth']+=1
                continue
            correlations=[corr(daily,s.coin,p.signal.coin,s.day) for p in live]
            if any(v is None or not np.isfinite(v) for v in correlations):
                blocks['missing_corr']+=1
                continue
            if any(abs(v)>=.7 for v in correlations):
                blocks['correlation']+=1
                continue
            eq=cash+sum(p.pnl[midnight-p.start] for p in live)
            margin=sum(p.exposure*p.ratios[midnight-p.start] for p in live)*.5
            stop=.1 if rule=='fixed' else s.vol
            amount=size(eq,peak,sum(p.risk for p in live),margin,stop,fee,
                        min(1.,s.depth/100000) if weighted else 1.)
            if amount<=0:
                blocks['risk']+=1
                continue
            now=datetime.combine(s.day,datetime.min.time(),timezone.utc)
            key=f"{s.coin}:{s.day}"
            # Historical ideal full fill, synchronized bar and entry clock.
            if guard.reserve(key,amount,now,now,stop)!="reserved":
                blocks["risk"]+=1
                continue
            if guard.fill(key,amount,amount)!="filled": raise ValueError("unprotected")
            t,price,why=s.stops[rule]
            part=None
            if exits is not None:
                t,price,why,part=exits(s,t,price,why)
                if part is not None and not 0<part<t: raise ValueError("partial timing")
            ratios=s.price[:t+1].copy()
            ratios[-1]=price
            pnl=amount*(1-ratios+s.funding[:t+1]-fee*(1+ratios))
            if part is not None:
                # Realized half stays in equity until final settlement. Only remaining half needs margin.
                pnl[part:]=.5*(pnl[part:]+pnl[part])
                ratios[part:]*=.5
            live.append(Position(s,midnight,midnight+t,amount,amount*(stop+fee*(2+stop)),ratios,pnl,why,part))
            max_open=max(max_open,len(live))
        start=midnight
        while live and start<midnight+1440:
            end=min(midnight+1440,min(p.end for p in live))
            equity=np.full(end-start+1,cash)
            gross=np.zeros(len(equity))
            for p in live:
                idx=slice(start-p.start,end-p.start+1)
                equity+=p.pnl[idx]
                gross+=p.exposure*p.ratios[idx]
            peaks=np.maximum.accumulate(np.maximum(equity,peak))
            reasons=breach(equity,peaks,opening,gross)
            hit=np.flatnonzero(reasons)
            j=int(hit[0]) if len(hit) else len(equity)-1
            peak=peaks[j]
            dd=max(dd,float(np.max(1-equity[:j+1]/peaks[:j+1])))
            margin_max=max(margin_max,float(gross[:j+1].max()/2))
            if len(hit):
                code=reasons[j]
                halted=code>=2
                daily_halts+=int(code==1)
                liquidations+=int(code==3)
                for p in live:
                    close(p,start+j,('','day','peak','liquidation')[code],.005 if code==3 else 0)
                live.clear()
                dd=max(dd,1-cash/peak)
                break
            for p in live.copy():
                if p.end==end:
                    close(p,end,p.reason)
                    live.remove(p)
            start=end
    assert not live and len(closed)+sum(blocks.values())==len(signals)
    assert abs(cash-1000-sum(t['net'] for t in closed))<1e-7
    weeks=Counter()
    for t in closed: weeks[t['day']-timedelta(days=t['day'].weekday())]+=t['net']
    return dict(n=len(closed),net=cash-1000,dd_pct=100*dd,worst=min((x['net'] for x in closed),default=0),
        ex5=cash-1000-sum(max(0,v) for _,v in weeks.most_common(5)),max_open=max_open,
        max_margin=margin_max,day_halts=daily_halts,halted=halted,liquidations=liquidations,
        over_plan=sum(t['net']< -t['planned']-1e-8 for t in closed),
        **{k:blocks[k] for k in (('missing','squeeze') if selector is not None else ())+('depth','capacity','correlation','missing_corr','risk','halted_entries')}),closed
