"""RE131–140 isolated accounts. Start from research/re131140."""
import sys
import numpy as np
import pandas as pd
sys.path.insert(0,'../re121130')
import experiment121 as old
s,p = old.s,old.p
ONE_SHOT = ('RE124','RE131','RE133')


def solve(values,cash,w,fee,fixed):
    """Match fixed fees to orders at final weights, including cost-induced sales."""
    total = sum(values)+cash
    n = np.count_nonzero(abs(total*w-values)>1e-8)
    for count in [n]+[k for k in range(len(values)+1) if k!=n]:
        after = total
        for _ in range(20):
            updated = total-fixed*count-fee*np.abs(w*after-values).sum()
            if abs(updated-after)<1e-10:
                break
            after = updated
        if updated>0 and np.count_nonzero(abs(updated*w-values)>1e-8)==count:
            return updated
    raise ValueError('inconsistent order count or insufficient cash')


def instructions(model,row):
    q,breadth,trend,_,short,long = row
    if model=='RE131':
        return 1.-.25*(short>long),None
    if model=='RE133':
        return 1.,None
    if model=='RE134':
        return max(.25,q-.25),50*trend
    if model=='RE135':
        return max(.25,breadth-.25*(short>long)),50*breadth
    return old.instructions(model,row)


def transfer(model,year,trend,wallet):
    if model=='RE133':
        amount = wallet if trend else 0.
        return amount,0. if year else amount
    return (wallet if year else 0.),0.


def simulate(data,model,cost,lag,saving=False):
    dates,lookup,op,close,rf,daily,prices,plan = data
    fee,fixed = s.FEES[cost]
    cf = .001 if cost=='base' else .002
    wallet = 0. if model in ('RE81','hold') else 50.
    cash = 1000.-wallet
    shares = np.zeros(3)
    coin = fees = moved = 0.
    deposits = np.zeros(len(dates))
    units = np.empty(len(dates))
    previous = None
    hw = 1000.
    due = resume = -1
    exits = trades = 0
    q,bt = 0.,0.
    etf = cash
    orders = {}
    events = []
    for j,i in enumerate(lookup):
        if j:
            wallet += p.old.interest(wallet,daily[j],1)
            coin *= prices[j]/prices[j-1]
        if i>=0:
            day = dates[i]
            if i:
                cash += p.old.interest(cash,rf[i],(day-dates[i-1]).days)
            if i in plan:
                goal,bgoal = instructions(model,plan[i])
                year = i==0 or dates[i-1].year!=day.year
                if model=='RE121':
                    reb = old.decide(previous,goal,shares*close[i-1]/etf if i else np.zeros(3))
                else:
                    reb = (i==0 or (model!='hold' and (year or previous!=goal)))
                previous = goal
                dep = 100. if saving and i else 0.
                deposits[i] = dep
                cash += dep
                orders[i+lag-1] = goal,bgoal,reb,dep,year,plan[i]
            execute = i in orders
            reb = False
            dep = 0.
            if execute:
                q,bt,reb,dep,year,row = orders[i]
                if model in ('RE124','RE131','RE133') and i>=lag:
                    amount,extra = transfer(model,year,row[2],wallet)
                    if amount:
                        moved += amount
                        events.append((day.date(),'transfer',amount))
                        cash += amount
                        wallet -= amount
                        if extra>3*fixed:
                            dep = extra  # internal purchase only, never added to deposits
                        elif extra:
                            events.append((day.date(),'cash_only',extra))
            if i==due:
                exits += 1
                resume = i+21
                events.append((day.date(),'exit',float(shares@op[i]+cash+coin+wallet)))
            paused = i<resume
            if paused:
                reb = execute = i==due
            if i==resume:
                if i in plan:
                    q,bt = instructions(model,plan[i])
                    orders.pop(i+lag-1,None)
                resume = due = -1
                reb = execute = True
                events.append((day.date(),'return',float(shares@op[i]+cash+wallet)))
            if reb or dep:
                # Only invest the new cash on non-rebalance dates.
                target = np.full(3,0. if paused else q/3)
                current = shares*op[i]
                v,free = (current,cash) if reb else (np.zeros(3),dep)
                post = solve(v,free,target,fee,fixed)
                charge = free+v.sum()-post
                delta = post*target-v
                fees += charge
                trades += np.count_nonzero(abs(delta)>1e-8)
                shares += delta/op[i]
                cash -= delta.sum()+charge
                if paused:
                    shares[:] = 0.
                if cash < -1e-6 or shares.min() < -1e-8:
                    raise ValueError('leverage')
            if (i==0 and model in ONE_SHOT) or (execute and bt is not None):
                desired = 0. if paused else (50. if model in ONE_SHOT else bt)
                coin,wallet,f = s.trade(coin,wallet,desired,cf)
                fees += f
            etf = cash+shares@close[i]
            if i==len(dates)-1:
                charge = fee*(shares@close[i])+fixed*(shares>1e-10).sum()
                trades += (shares>1e-10).sum()
                fees += charge
                etf -= charge
        excess = (coin-.05*(coin+wallet+etf))/(1-.05*cf)
        cap = min(50.,coin-max(0.,excess))
        coin,wallet,f = s.trade(coin,wallet,0. if j==len(lookup)-1 else cap,cf)
        fees += f
        total = etf+coin+wallet
        if coin>.05*total+1e-7 or total<=0:
            raise ValueError('invalid equity')
        if i>=0:
            units[i] = total
            if model=='RE127' and due<0:
                if events and events[-1][:2]==(day.date(),'return'):
                    hw = total
                hw = max(hw,total)
                if total<=.90*hw:
                    due = i+lag
                    events.append((day.date(),'signal',total))
    tw = old.index(units,deposits)
    return pd.Series(tw,index=dates),units[-1],fees,trades,exits,moved,events,deposits,units


