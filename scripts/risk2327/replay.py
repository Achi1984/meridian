"""Fixed signals from #2317. No API or account access."""
import csv, json, math
from datetime import date

def load():
    rows={}
    for i in range(10):
        with open(f'weeks{i}.jsonl') as f:
            for d,legs in map(json.loads,f):
                assert d not in rows and '2021-12-01'<=d<'2026-12-01' and date.fromisoformat(d).weekday()==0
                assert legs[0][0]=='ETHUSDT' and len(legs)>1
                for c,s,dist,start,end,marks,events in legs:
                    assert len(marks)==120 and min(start,end,*marks)>0
                    assert (c=='ETHUSDT' and s==0) or (s in (-1,1) and dist>0)
                rows[d]=legs
    assert len(rows)==93
    return sorted(rows.items())

def week(cash,legs,pos,fee):
    gross=sum(map(abs,pos))
    path=[-2*fee*gross]+[0.]*120
    exposure=[0.]*121
    net=[]
    fees=paid=0.
    for p,(_,_,_,start,end,marks,events) in zip(pos,legs,strict=True):
        rates={h:r for h,_,r in events if 0<h<=120}
        funding=0.
        for h,x in enumerate(marks,1):
            ratio=x/start
            funding+=p*ratio*rates.get(h,0)
            path[h]+=p*(ratio-1)-fee*abs(p)*(1+ratio)-funding
            exposure[h]+=abs(p)*ratio
        cost=fee*abs(p)*(1+end/start)
        fees+=cost
        paid+=funding
        net.append(p*(end/start-1)-cost-funding)
    if any(cash+v<=.05*e for v,e in zip(path,exposure)):
        raise ValueError('margin breached')
    path.append(sum(net))
    return path,dict(alt=sum(net[1:]),eth=net[0],fees=fees,paid=paid,nominal=gross)

