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

def positions(cash,legs,hedge,matched):
    alt=[s*min(1000,.9*cash,.01*cash/dist)/6 for _,s,dist,*_ in legs[1:]]
    full=-sum(alt)
    gross=sum(map(abs,alt))
    scale=(gross+abs(full))/(gross+hedge*abs(full)) if matched else 1
    return [scale*p for p in [hedge*full,*alt]]

def week(cash,legs,hedge,matched,fee):
    pos=positions(cash,legs,hedge,matched)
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

def account(rows,hedge,matched,fee,skip=()):
    cash=peak=1000.
    dd=0.
    ledger=[]
    for d,legs in rows:
        if d in skip:
            continue
        path,parts=week(cash,legs,hedge,matched,fee)
        for v in path:
            peak=max(peak,cash+v)
            dd=max(dd,1-(cash+v)/peak)
        cash+=path[-1]
        ledger.append(dict(day=d,net=path[-1],**parts))
    totals={k:sum(r[k] for r in ledger) for k in ('alt','eth','fees','paid','nominal')}
    assert math.isclose(cash-1000,totals['alt']+totals['eth'],abs_tol=1e-8)
    return dict(n=len(ledger),net=cash-1000,dd=100*dd,**totals),ledger

def run():
    data=load()
    results=[]
    for block in ('early','late'):
        rows=[r for r in data if (r[0]<'2024')==(block=='early')]
        for ratio,match in [(1,False),(.5,False),(0,False),(.5,True),(0,True)]:
            item=dict(block=block,hedge=ratio,matched=match)
            for mult in (1,2):
                args=rows,ratio,match,.001*mult
                summary,ledger=account(*args)
                skip=[r['day'] for r in sorted(ledger,key=lambda x:-x['net'])[:5]]
                trimmed=account(*args,skip)[0]['net']
                if mult==1:
                    item.update(summary,ex5=trimmed)
                else:
                    item.update(double=summary['net'],both=trimmed)
            if ratio==1:
                ref=item
            item['passes_block']=ratio!=1 and item['net']>ref['net'] and item['dd']<=ref['dd'] and item['both']>0
            results.append(item)
    return results

if __name__=='__main__':
    rows=run()
    with open('results.csv','w') as f:
        out=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        for row in rows:
            out.writerow({k:round(v,8) if isinstance(v,float) else v for k,v in row.items()})
