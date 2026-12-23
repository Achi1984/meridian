"""Alternative inventory replay for the frozen, non-liquidated sample only."""
import csv
import math
from study import load

def check(a,b):
    assert math.isclose(a,float(b),abs_tol=1e-6,rel_tol=0), (a,b)

def replay(rows,rule,mult,skip):
    fee=mult/1000
    cash=peak=1000.
    dd=0.
    profits={}
    daily=rule in ('hedge','hedge_scale')
    scale=rule in ('scale_hour','scale_min','hedge_scale')
    even=rule.startswith('even')
    step=60 if rule.endswith('hour') else 1
    end=int(rule)*60 if rule.isnumeric() else 7200
    for day,_,weights,legs in rows:
        if day in skip:
            continue
        q,m,accrued=legs
        alt=[s*min(1000,.9*cash,cash*.01/d)/6 for d,s in weights]
        pos=[-sum(alt)]+alt
        gross=sum(map(abs,pos))
        bal=cash-fee*gross
        dd=max(dd,1-(bal-fee*gross)/peak)
        armed=False
        sold=0
        pending=None
        due=end
        prev=0
        def value(t):
            v=bal
            exp=0.
            for j,u in enumerate(pos):
                z=u*m[j,t]
                v+=z
                exp+=abs(z)
            v-=exp*fee
            assert v>.05*exp
            return v
        for t in range(1,end+1):
            if t%60==0:
                for j,u in enumerate(pos):
                    bal-=u*(accrued[j,t]-accrued[j,prev])
                prev=t
            nav=value(t)
            peak=max(peak,nav)
            dd=max(dd,1-nav/peak)
            if t==end or t==due:
                target=[0.]*len(pos) if t==end else pending
                for j,u in enumerate(pos):
                    change=(target[j]-u)*q[j,t]
                    bal-=change+abs(change)*fee
                pos=target
                if not any(pos):
                    peak=max(peak,bal)
                    dd=max(dd,1-bal/peak)
                    break
                nav=value(t)
                peak=max(peak,nav)
                dd=max(dd,1-nav/peak)
            if t%step:
                continue
            gain=(nav-cash)/gross
            armed=armed or gain>=.01
            if even and armed and gain<=0:
                pending=[0.]*len(pos)
                due=t+step
            if scale or daily:
                goal=max(sold,int(gain>=.01)+int(gain>=.02)) if scale else 0
                rebalance=daily and t%1440==0
                if goal>sold or rebalance:
                    pending=[u*(3-goal)/(3-sold) for u in pos]
                    if rebalance:
                        pending[0]=-sum(pending[j]*m[j,t] for j in range(1,len(pos)))/m[0,t]
                    sold=goal
                    due=t+step
        profits[day]=bal-cash
        cash=bal
    return profits,100*dd

if __name__=='__main__':
    data=load()
    with open('results.csv') as f:
        for r in csv.DictReader(f):
            rows=data[r['block'],r['family']]
            for mult in (1,2):
                out,draw=replay(rows,r['rule'],mult,[])
                check(sum(out.values()),r['net' if mult==1 else 'double'])
                check(draw,r['dd' if mult==1 else 'double_dd'])
                trimmed,_=replay(rows,r['rule'],mult,sorted(out,key=out.get,reverse=True)[:5])
                check(sum(trimmed.values()),r['ex5' if mult==1 else 'combined'])
    print('Independent minute loop reproduced account results and stress')
