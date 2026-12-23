"""One historical account per block, entry family, exit rule, cost and omission set."""
import csv,gzip,json
from collections import defaultdict
from statistics import mean,median
import numpy as np

FIXED=(12,24,48,72,96,120)
EXITS=(*FIXED,'flow','scale','even','combined')


def write(name,rows):
    with open(name+'.csv','w') as f:
        out=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        for row in rows:
            out.writerow({k:round(float(v),8) if isinstance(v,(float,np.floating)) else v for k,v in row.items()})


def leg(raw):
    q,path,events,oi=raw
    if len(q)!=121 or len(path)!=121 or not all(q) or not all(path):
        raise ValueError('quotes')
    price=np.array([v[0] for v in q])/q[0][0]
    marks=np.array(path)/q[0][0]
    payments=np.zeros(121)
    past=[e for e in events if e[0]<=0]
    if not past or past[-1][0]<=-8:
        raise ValueError('funding start')
    last,interval,rate=past[-1]
    latest=np.full(121,float(rate))
    for h,i,r in events:
        if h>0:
            if h-last!=i and not (i!=interval and 0<h-last<i and h%i==0):
                raise ValueError('funding gap')
            payments[h]=marks[h]*r
            latest[h:]=r
            last,interval=h,i
    if 120-last>=interval:
        raise ValueError('funding end')
    return price,marks,payments,latest,np.array([v[1] for v in q]),np.array([None]+oi if oi else [None]*121,dtype=float)


def load():
    groups=defaultdict(list)
    with open('entries.csv') as f:
        for r in csv.DictReader(f):
            groups[r['day']].append(r)
    data={}
    for i in range(4):
        with gzip.open(f'weekexit{i}.gz','rt') as f:
            for d,c,*w in map(json.loads,f):
                assert (d,c) not in data
                data[d,c]=w
    assert len(data)==sum(len(g)+1 for g in groups.values())
    days=defaultdict(list)
    audit=[]
    for d,rows in groups.items():
        block=rows[0]['block']
        for family in ('reference','pair_eth'):
            active=[r for r in rows if int(r[family])]
            if not active:
                continue
            weights=[(float(r['distance']),int(r[family])) for r in active]
            legs,errors=[],[]
            for c in ['ETHUSDT']+[r['coin'] for r in active]:
                try:
                    legs.append(leg(data[d,c]))
                except ValueError as exc:
                    errors.append(c+' '+str(exc))
            audit.append(dict(block=block,day=d,family=family,reason=' | '.join(errors)))
            if not errors:
                days[block,family].append((d,weights,tuple(np.array(x) for x in zip(*legs))))
    write('coverage',audit)
    return days


def sizes(cash,weights):
    p=[side*min(1000,.9*cash,.01*cash/dist)/6 for dist,side in weights]
    return np.array([-sum(p),*p])


def warnings(pos,marks,latest,volume,oi):
    flags=np.zeros((121,4),dtype=bool)
    gross=pos@(marks-1)
    v=volume[1:].sum(axis=0)
    v6=np.convolve(v,np.ones(6),'valid')
    flags[12:,0]=v6[6:-1]<v6[:-7]
    changes=oi[1:,12:]/oi[1:,6:-6]-1
    flags[12:,1]=(abs(pos[1:])@changes)<0
    flags[12:,2]=(pos@(latest*marks))[12:]>0
    flags[12:,3]=gross[12:]<gross[6:-6]
    return flags


def simulate(cash,weights,legs,rule,fee):
    q,m,payments,rates,volume,oi=legs
    pos=sizes(cash,weights)
    nominal=abs(pos).sum()
    horizon=rule if rule in FIXED else 120
    flow=rule in ('flow','combined')
    scale=rule in ('scale','combined')
    even=rule in ('even','combined')
    flags=warnings(pos,m,rates,volume,oi) if flow else None
    execution=pos@(q-1)-fee*(abs(pos)@q)
    exposure=abs(pos)@m
    mark=pos@(m-1)-fee*exposure
    payments=pos@payments
    realized=-fee*nominal
    remaining=3
    armed=False
    pending=0
    reason='time'
    path=[-2*fee*nominal]
    peak=0.
    peak_hour=0
    partials=0
    for h in range(1,horizon+1):
        frac=remaining/3
        realized-=frac*payments[h]
        marked=realized+frac*mark[h]
        path.append(marked)
        if marked>peak:
            peak,peak_hour=marked,h
        if cash+marked<=.05*frac*exposure[h]:
            path.append(marked-.01*frac*exposure[h])
            reason='liquidation'
            break
        if h==horizon:
            pending=remaining
        if pending:
            realized+=pending/3*execution[h]
            remaining-=pending
            if not remaining:
                path.append(realized)
                if realized>peak:
                    peak,peak_hour=realized,h
                break
            partials+=pending
            pending=0
            marked=realized+remaining/3*mark[h]
            if marked>peak:
                peak,peak_hour=marked,h
            path.append(marked)
        if marked>=.01*nominal:
            armed=True
        if even and armed and marked<=0:
            pending,reason=remaining,'even'
        elif flow and armed and h>=12 and flags[h].sum()>=3:
            pending,reason=remaining,'flow'
        elif scale:
            target=int(marked>=.01*nominal)+int(marked>=.02*nominal)
            pending=max(0,target-partials)
    return dict(nominal=nominal,net=path[-1],high=peak,peak_hour=peak_hour,
                giveback=peak-path[-1],exit_hour=h,reason=reason,thirds=partials,path=path)


def account(rows,rule,fee,skip=()):
    cash=peak=1000.
    dd=0.
    log=[]
    for day,weights,legs in rows:
        if day in skip:
            continue
        result=simulate(cash,weights,legs,rule,fee)
        for x in result.pop('path'):
            peak=max(peak,cash+x)
            dd=max(dd,1-(cash+x)/peak)
        cash+=result['net']
        log.append(dict(day=day,balance=cash,**result))
        if cash<=0 or result['reason']=='liquidation':
            break
    return dict(n=len(log),net=cash-1000,dd=100*dd,liq=any(t['reason']=='liquidation' for t in log)),log


def run():
    results,ledger,profile=[],[],[]
    for (block,family),rows in sorted(load().items()):
        cohort=[]
        for rule in EXITS:
            key=dict(block=block,family=family,rule=rule)
            row=key.copy()
            for mult in (1,2):
                args=rows,rule,.001*mult
                full,log=account(*args)
                skip=[t['day'] for t in sorted(log,key=lambda x:-x['net'])[:5]]
                stress,trim=account(*args,skip)
                for n,lines in ((0,log),(5,trim)):
                    ledger.extend(dict(**key,cost=mult,trim=n,**t) for t in lines)
                if mult==1:
                    row.update(**full,ex5=stress['net'])
                    profile.append(dict(**key,avg_high=mean(t['high'] for t in log),
                        avg_giveback=mean(t['giveback'] for t in log),
                        median_peak_hour=median(t['peak_hour'] for t in log if t['high']>0),
                        green_to_red=sum(t['high']>0 and t['net']<0 for t in log),
                        scaled=sum(t['thirds']>0 for t in log),
                        flow=sum(t['reason']=='flow' for t in log),
                        even=sum(t['reason']=='even' for t in log),
                        even_loss=sum(t['reason']=='even' and t['net']<0 for t in log)))
                else:
                    row.update(double=full['net'],double_dd=full['dd'],combined=stress['net'])
                row['any_liq']=bool(row.get('any_liq') or full['liq'] or stress['liq'])
            cohort.append(row)
        ref=next(r for r in cohort if r['rule']==96)
        for row in cohort:
            row['passed']=row['n']>=30 and row['net']>max(0,ref['net']) and row['combined']>0 and not row['any_liq'] and row['dd']<=ref['dd']
        results.extend(cohort)
    write('results',results)
    write('profile',profile)
    write('ledger',ledger)


if __name__=='__main__':
    run()
