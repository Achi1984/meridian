"""V12.98–102. Portfolio simulation with closed-bar signals and causal order reservations.

Exposure clock starts at the submission candle. A maker order expires at
its close. Its exact intrabar fill time is unknown, so 32 bars from
submission can mean 465–480 minutes after the fill. Strict trade-through
and an extra depth scenario proxy queue uncertainty, not actual fills.
Missing funding is an offline data-quality exclusion, not a trading rule.
"""
from collections import defaultdict
from functools import lru_cache
from math import fsum, isfinite
from statistics import median

from paper import BAR, FEE, signal

EXECUTIONS = ('taker','maker','queue')
THRESHOLDS = (None,.50,.65,.75,.85)
MAKER = .0002
DEPTH = .0005
HOLD = 32


def preprocess(data):
    """Inputs must have a common calendar and independently verified funding gaps."""
    signals=defaultdict(list)
    first=next(iter(data.values()))['bars']
    t0,n=first[0]['time'],len(first)
    if t0%BAR:
        raise ValueError('calendar')
    for coin,item in data.items():
        b=item['bars']
        if len(b)!=n or any(x['time']!=t0+i*BAR for i,x in enumerate(b)):
            raise ValueError('unaligned '+coin)
        if any(type(t)!=int or t%BAR or not isfinite(r) or abs(r)>=1 for t,r in item['rates'].items()):
            raise ValueError('funding '+coin)
        if any(t%BAR for t in item['gaps']):
            raise ValueError('gap timestamp '+coin)
        for i in range(97,n):
            if signal(b,i):
                volume=median(x['volume'] for x in b[i-97:i-1])
                if volume>0:
                    signals[i].append((-b[i-1]['volume']/volume,coin))
    for group in signals.values():
        group.sort()

    @lru_cache(maxsize=250000)
    def corr(a,b,i):
        def centered(coin):
            bs=data[coin]['bars']
            returns=[bs[k]['close']/bs[k-1]['close']-1 for k in range(i-96,i)]
            mu=fsum(returns)/96
            return [x-mu for x in returns]
        x,y=centered(a),centered(b)
        den=(fsum(u*u for u in x)*fsum(v*v for v in y))**.5
        return 1. if den==0 else fsum(u*v for u,v in zip(x,y))/den

    return data,signals,corr,t0,n


def simulate(prepared,start_idx,end_idx,coins,threshold,execution,rotations=None,ledger=None):
    """Flat start, end exclusive. Held coins cannot resignal before their exit."""
    data,signals,corr,t0,n=prepared
    universe=set(coins)
    if not (97<=start_idx<end_idx<=n and execution in EXECUTIONS
            and threshold in THRESHOLDS and universe and universe<=data.keys()):
        raise ValueError('invalid simulation')
    fee=FEE if execution=='taker' else MAKER
    tally=dict(signals=0,orders=0,fills=0,nonfills=0,marketable=0,unreached=0,
               queue_miss=0,corr_blocked=0,cash_blocked=0,excluded=0)
    permitted=universe
    rotations=rotations or {}
    held={}
    cash=peak=equity=5000.
    cost=funding=dd=open_cost=0.
    closed=[]
    for i in range(start_idx,end_idx):
        if i in rotations:
            permitted=set(rotations[i])
            if not permitted<=universe:
                raise ValueError('unknown rotation')
        candidates=signals.get(i)
        if not held and not candidates:
            continue
        t=t0+i*BAR
        # The opening settlement applies before fills. Include the exit, exclude entry.
        for c,p in sorted(held.items()):
            item=data[c]
            value=p['qty']*item['bars'][i]['open']
            pay=value*item['rates'].get(t,0.)
            cash-=pay
            funding+=pay
            p['funding']+=pay
            if i==p['exit']:
                cash+=value*(1-FEE)
                cost+=value*FEE
                closed.append(value*(1-FEE)-p['basis']-p['funding'])
                if ledger is not None:
                    ledger.append(dict(coin=c,entry_ms=t-HOLD*BAR,exit_ms=t,net=closed[-1],
                                       cost=value*FEE+p['basis']*fee/(1+fee),funding=p['funding']))
                del held[c]

        # Reserve all candidate orders *before* inspecting the submission candle low.
        # Neither an unfilled order nor its buying power is recycled intrabar.
        requests={}
        available=cash
        for _,c in candidates or ():
            if c not in permitted or c in held:
                continue
            tally['signals']+=1
            if any(t<gap<=t0+min(i+HOLD,end_idx-1)*BAR for gap in data[c]['gaps']):
                tally['excluded']+=1
                continue
            if threshold is not None and any(corr(c,d,i)>=threshold for d in (*held,*requests)):
                tally['corr_blocked']+=1
                continue
            if len(held)+len(requests)>=5 or available<1+fee:
                tally['cash_blocked']+=1
                continue
            amount=min(1000.,available/(1+fee))
            available-=amount*(1+fee)
            requests[c]=amount
            tally['orders']+=1

        for c,amount in requests.items():
            b=data[c]['bars']
            x=b[i]['open']
            if execution!='taker':
                limit=b[i-1]['close']*(1-DEPTH)
                if x<=limit:
                    tally['marketable']+=1
                    continue
                if b[i]['low']>=limit:
                    tally['unreached']+=1
                    continue
                if execution=='queue' and b[i]['low']>=limit*(1-DEPTH):
                    tally['queue_miss']+=1
                    continue
                x=limit
            tally['fills']+=1
            cost+=amount*fee
            basis=amount*(1+fee)
            cash-=basis
            held[c]=dict(exit=i+HOLD,qty=amount/x,basis=basis,funding=0.)
        gross=fsum(data[c]['bars'][i]['close']*p['qty'] for c,p in held.items())
        open_cost=gross*FEE
        equity=cash+gross-open_cost
        peak=max(peak,equity)
        dd=max(dd,100*(1-equity/peak))

    net=equity-5000
    tally['nonfills']=tally['orders']-tally['fills']
    best=sorted((x for x in closed if x>0),reverse=True)[:3]
    return dict(net=net,stress=net-cost-open_cost,dd=dd,n=len(closed),open=len(held),
                realized=fsum(closed),cost=cost+open_cost,funding=funding,
                without3=net-fsum(best),**tally)
