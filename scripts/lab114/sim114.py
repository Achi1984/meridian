"""Research-only V12.109–114. Same entry signals, independently reserved collateral.

Both sides reserve full notional, with no leverage. No exchange liquidation
or maintenance-margin model. Stress charges each trade fee twice on the same
historical positions and quantities. It is not a second capital path.
Default offline complete-window exclusions match V12.108. causal=True instead
estimates an exit at the last available close if a gap is encountered.
"""
from array import array
from collections import defaultdict
from hashlib import sha256
import json
from math import fsum, isclose
from pathlib import Path
from replay108 import (START, TEST, HALF, END, FIRST, MID, LAST, MONTHS, BAR, FEE,
                       MAKER, DEPTH, HOLD, select, correlations, prepare as _prepare)


def prepare(coin, item, signals, start=START):
    fields = _prepare(coin, item, signals, start)
    return fields + (array('d', (bar['high'] if bar else 0. for bar in item['bars'])),)


def load(folder):
    folder = Path(folder)
    meta = json.loads((folder/'manifest.json').read_text())
    if (meta['start'],meta['test_start'],meta['end_exclusive']) != (START,TEST,END):
        raise ValueError('wrong calendar')
    data, signals = {}, defaultdict(list)
    for c,m in sorted(meta['markets'].items()):
        if not c.isalnum():
            raise ValueError('bad coin')
        raw=(folder/(c+'.json')).read_bytes()
        if sha256(raw).hexdigest()!=m['sha256']:
            raise ValueError('hash mismatch '+c)
        item=json.loads(raw)
        if len(item['bars'])!=LAST:
            raise ValueError('calendar '+c)
        data[c]=prepare(c,item,signals)
    for rows in signals.values():
        rows.sort()
    return meta,data,signals


def distance(series, i):
    _, closes, lows, _, _, highs = series
    true_range = fsum(max(highs[k],closes[k-1])-min(lows[k],closes[k-1])
                      for k in range(i-14, i))
    return min(.08, max(.01, 2*true_range/(14*closes[i-1])))


def simulate(data, signals, corr, start, end, execution, side, risk, ledger=None, causal=False):
    """Bar numbers refer to START. Exit 'open' means marked at final close.
    Positive funding denotes outflow. Drawdown sampled at 15m closes.
    Price stops fill at the worse of stop and gap-open, starting on fill bar.
    Wall detects breaches at closes and flattens at next open, before entries.
    """
    if (execution not in ('maker','taker','queue') or side not in ('long','short')
            or risk not in ('fixed','adaptive','wall') or not 97 <= start < end):
        raise ValueError('invalid simulation')
    sign=1 if side=='long' else -1
    fee=FEE if execution=='taker' else MAKER
    tally=dict(signals=0,orders=0,fills=0,marketable=0,unreached=0,queue_miss=0,
               corr_blocked=0,cash_blocked=0,volume_blocked=0,excluded=0,
               stops=0,halted=0,daily_halts=0,gap_exits=0)
    held={}
    cash=peak=equity=day_start=5000.
    cost=funding=dd=open_cost=0.
    closed=[]
    pause_until=-1
    flatten=None

    def book(c,i,x,reason):
        nonlocal cash,cost
        p=held.pop(c)
        value=p['qty']*x
        gross=sign*(value-p['amount'])
        exit_fee=value*FEE
        fees=p['amount']*fee+exit_fee
        pnl=gross-fees-p['funding']
        if reason!='open':
            cash+=value*(1-FEE) if sign==1 else p['amount']+gross-exit_fee
            cost+=exit_fee
            closed.append(pnl)
        if ledger is not None:
            ledger.append(dict(coin=c,entry_i=p['at'],exit_i=i,entry=p['entry'],exit=x,
                               amount=p['amount'],qty=p['qty'],gross=gross,cost=fees,
                               funding=p['funding'],net=pnl,reason=reason))

    for i in range(start,end):
        if i%96==0:
            day_start=equity
        candidates=signals.get(i)
        if not held and not candidates and not flatten:
            continue
        for c,p in sorted(held.items()):
            opens,closes,_,rates,gaps,_=data[c]
            if opens[i]==0 or i in gaps:
                if not causal:
                    raise ValueError('unexpected coverage gap')
                tally['gap_exits']+=1
                book(c,i-1,closes[i-1],'gap')
                continue
            pay=sign*p['qty']*opens[i]*rates.get(i,0.)
            cash-=pay
            funding+=pay
            p['funding']+=pay
            if flatten or i==p['at']+HOLD:
                book(c,i,opens[i],flatten or 'time')
        liquidating=bool(flatten)
        flatten=None
        if tally['halted'] or liquidating or i<pause_until or equity<=0:
            candidates=()
        requests={}
        available=cash
        until=min(i+HOLD,end-1)
        for _,c,liquid in candidates or ():
            if c in held:
                continue
            tally['signals']+=1
            if not liquid:
                tally['volume_blocked']+=1
                continue
            opens,_,_,_,gaps,_=data[c]
            if not causal and (0. in opens[i:until+1] or any(i<g<=until for g in gaps)):
                tally['excluded']+=1
                continue
            if len(held)+len(requests)>=5 or available<1+fee:
                tally['cash_blocked']+=1
                continue
            if any(corr(c,d,i)>=.65 for d in (*held,*requests)):
                tally['corr_blocked']+=1
                continue
            amount=min(1000.,available/(1+fee))
            dist=None
            if risk!='fixed':
                dist=distance(data[c],i)
                amount=min(amount,.005*equity/(dist+fee+FEE*(1-sign*dist)))
                if amount<1:
                    tally['cash_blocked']+=1
                    continue
            available-=amount*(1+fee)
            requests[c]=amount,dist
            tally['orders']+=1

        # No missed order or intrabar exit can fund another order this bar.
        for c,(amount,dist) in requests.items():
            opens,closes,lows,_,_,highs=data[c]
            x=opens[i]
            if not x:
                tally['excluded']+=1
                continue
            if execution!='taker':
                limit=closes[i-1]*(1-sign*DEPTH)
                extreme=lows[i] if sign==1 else highs[i]
                if sign*(x-limit)<=0:
                    tally['marketable']+=1
                    continue
                if sign*(extreme-limit)>=0:
                    tally['unreached']+=1
                    continue
                if execution=='queue' and sign*(extreme-limit*(1-sign*DEPTH))>=0:
                    tally['queue_miss']+=1
                    continue
                x=limit
            tally['fills']+=1
            cost+=amount*fee
            cash-=amount*(1+fee)
            held[c]=dict(at=i,qty=amount/x,amount=amount,funding=0.,entry=x,
                         stop=None if dist is None else x*(1-sign*dist))
        if risk!='fixed':
            for c,p in list(held.items()):
                opens,_,lows,_,_,highs=data[c]
                stop=p['stop']
                if lows[i]<=stop if sign==1 else highs[i]>=stop:
                    x=min(opens[i],stop) if sign==1 else max(opens[i],stop)
                    tally['stops']+=1
                    book(c,i,x,'stop')
        gross=fsum(data[c][1][i]*p['qty'] for c,p in held.items())
        open_cost=gross*FEE
        collateral=gross if sign==1 else 2*fsum(p['amount'] for p in held.values())-gross
        equity=cash+collateral-open_cost
        peak=max(peak,equity)
        dd=max(dd,100*(1-equity/peak))
        if not tally['halted']:
            if equity<=0 or (risk=='wall' and equity<=peak*.85):
                tally['halted']=1
                flatten='halt'
            elif risk=='wall' and i>=pause_until and equity<=day_start*.97:
                pause_until=(i//96+1)*96
                tally['daily_halts']+=1
                flatten='daily'
    net=equity-5000
    stress=net-cost-open_cost
    best=fsum(sorted((x for x in closed if x>0), reverse=True)[:3])
    count=len(held)
    if ledger is not None:
        for c in sorted(held):
            book(c,end-1,data[c][1][end-1],'open')
        if not isclose(fsum(t['net'] for t in ledger[-tally['fills']:]) if tally['fills'] else 0.,
                       net,abs_tol=1e-6):
            raise ValueError('ledger discrepancy')
    return dict(net=net,stress=stress,dd=dd,n=len(closed),open=count,
                realized=fsum(closed),cost=cost+open_cost,funding=funding,
                without3=net-best,**tally)
