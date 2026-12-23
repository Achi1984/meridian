"""Offline cross-margin simulation for #2355. Independent from all running accounts."""
from dataclasses import dataclass
from datetime import timedelta,datetime,timezone
from collections import defaultdict,Counter
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'risk'))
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
    fees: np.ndarray
    funding: np.ndarray
    events: dict


def position(s,start,amount,fee,mode):
    """Vector of net liquidation values. Every element uses only events through that minute."""
    t,fill,why=s.stop
    if not 0<t<len(s.price) or len(s.funding)!=len(s.price) or not np.isfinite(fill) or fill<=0:
        raise ValueError('invalid stop or path')
    side=s.side
    stop_ratio=1-side*s.vol
    budget=s.vol+fee*(1+stop_ratio)
    price=np.array(s.price[:t+1],dtype=float)
    price[-1]=fill
    funding=np.asarray(s.funding[:t+1],dtype=float)
    if (price[0]!=1 or np.any(price<=0) or not np.isfinite(price).all()
        or not np.isfinite(funding).all() or funding[0]!=0):
        raise ValueError('invalid price or funding')
    events={'partial':None,'reduced':None,'restored':None}
    part=s.part if s.part is not None and 0<s.part<t else None
    alarm=s.alarm
    if (side==-1 and alarm is not None and 0<alarm<(part or t) and
        (mode=='reduce' or (mode=='oi' and s.oi is not None and np.isfinite(s.oi) and s.oi<0))):
        events['reduced']=alarm
        r=alarm+60
        if r<(part or t) and price[r]<1:
            # At the original short stop the restoration changes gross PnL by
            # half the re-entry minus reduction spread and incurs two extra fills.
            carry=.5*(funding[alarm]+funding[r])
            spread=.5*(price[r]-price[alarm])
            extra=.5*fee*(price[r]+price[alarm])
            if spread+carry>=extra:
                events['restored']=r
        if events['restored'] is None:
            part=None
    events['partial']=part
    gross=side*(price-1)
    fees=fee*(1+price)
    carry=-side*funding
    ratios=price.copy()
    # A signed change in open units affects future PnL, including the exit
    # reserve on remaining units. Funding at the event itself uses prior units.
    for name in ('reduced','restored','partial'):
        k=events[name]
        if k is None: continue
        change=.5 if name=='restored' else -.5
        gross[k:]+=side*change*(price[k:]-price[k])
        fees[k:]+=fee*(abs(change)*price[k]+change*price[k:])
        carry[k:]-=side*change*(funding[k:]-funding[k])
        ratios[k:]+=change*price[k:]
    pnl=amount*(gross+carry-fees)
    return Position(s,start,start+t,amount,amount*budget,ratios,pnl,why,
                    amount*fees,amount*carry,events)


def simulate(signals,daily,bp,mode):
    if mode not in ('plain','reduce','oi') or bp not in (10,20):
        raise ValueError('unregistered scenario')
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
        events={name:k if k is not None and k<=j else None for name,k in p.events.items()}
        closed.append(dict(day=p.signal.day,coin=p.signal.coin,side=p.signal.side,
            minutes=j,reason=reason,amount=p.exposure,planned=p.risk,net=value,
            fees=p.fees[j],funding=p.funding[j],penalty=extra*p.ratios[j]*p.exposure,**events))
    for midnight in range(min(bytime,default=0),max(bytime,default=0)+7201,1440):
        batch=sorted(bytime.get(midnight,[]),key=lambda x:x.coin)
        if halted:
            blocks['halted_entries']+=len(batch)
            continue
        opening=cash+sum(p.pnl[midnight-p.start] for p in live)
        for s in batch:
            if len(live)>=3:
                blocks['capacity']+=1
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
            stop=s.vol
            if s.side not in (-1,1) or not .08<=stop<=.30: raise ValueError('side or volatility')
            # wall.size uses the short stop-cost convention. Solve for an
            # equivalent input distance for a long to preserve its risk budget.
            distance=stop if s.side==-1 else stop*(1-fee)/(1+fee)
            amount=size(eq,peak,sum(p.risk for p in live),margin,distance,fee,1.)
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
            live.append(position(s,midnight,amount,fee,mode))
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
        **{k:blocks[k] for k in ('depth','capacity','correlation','missing_corr','risk','halted_entries')}),closed
