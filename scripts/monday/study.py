"""Offline account replay. Each Monday can open at most one basket."""
import csv,gzip,json
from collections import defaultdict
from datetime import datetime,timedelta,timezone
from statistics import mean
from zoneinfo import ZoneInfo
import numpy as np

TIMES=(-120,-60,0,420,480,810,870)
BTC,ETH='BTCUSDT','ETHUSDT'
MODES=('eth','tier','mix','both')


def times(day):
    base=datetime.fromisoformat(day)
    def local(zone,h,m=0,offset=0):
        dt=(base+timedelta(days=offset)).replace(hour=h,minute=m,tzinfo=ZoneInfo(zone))
        return int((dt.astimezone(timezone.utc)-base.replace(tzinfo=timezone.utc)).total_seconds()/60)
    return dict(utc=0,futures=local('America/New_York',18,0,-1),
                europe=local('Europe/Berlin',9),us=local('America/New_York',9,30))


def window(w,start):
    q,path,rates=w
    i=TIMES.index(start)
    a,b=q[i],q[i+len(TIMES)]
    if not a or not b:
        raise ValueError('trade')
    marks=path[120+start:120+start+721]
    if len(marks)!=721 or not all(marks):
        raise ValueError('mark')
    marks=np.array(marks)/a
    paid=np.zeros(721)
    past=[x for x in rates if x[0]<=start]
    if not past or start-past[-1][0]>=480:
        raise ValueError('funding start')
    last,interval,_=past[-1]
    for t,h,v in rates:
        if start<t<=start+720:
            if t-last!=60*h and not (h!=interval and 0<t-last<60*h and t%(60*h)==0):
                raise ValueError('funding gap')
            paid[t-start]=marks[t-start]*v
            last,interval=t,h
    if start+720-last>=interval*60:
        raise ValueError('funding end')
    return marks,paid.cumsum(),b/a


def write(name,rows):
    with open(name+'.csv','w') as f:
        out=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        for row in rows:
            out.writerow({k:round(float(v),8) if isinstance(v,(float,np.floating)) else v for k,v in row.items()})


def load():
    groups=defaultdict(dict)
    with open('signals.csv') as f:
        for r in csv.DictReader(f):
            groups[r['day']][r['coin']]=r
    data={}
    for i in range(4):
        with gzip.open(f'monday{i}.gz','rt') as f:
            for d,c,*w in map(json.loads,f):
                assert (d,c) not in data
                data[d,c]=w
    assert len(data)==1285 and len(groups)==257
    days=[]
    coverage=[]
    for d,rows in groups.items():
        assert d<'2026-11-30' and len(rows)==5
        alt=[c for c in rows if c not in (BTC,ETH)]
        active=[c for c in alt if rows[c]['selected']=='1']
        block=rows[BTC]['block']
        errors=set()
        inputs={}
        if active:
            for label,start in times(d).items():
                legs=[]
                for c in [BTC,ETH]+active:
                    try:
                        legs.append(window(data[d,c],start))
                    except ValueError as exc:
                        errors.add(c+' '+str(exc))
                if not errors:
                    inputs[label]=tuple(np.array(x) for x in zip(*legs))
        reason=' | '.join(sorted(errors)) if active else 'no signal'
        coverage.append(dict(day=d,block=block,active=len(active),reason=reason))
        if reason:
            continue
        def weekend(c):
            return float(rows[c]['weekend'])
        strength=weekend(ETH)>weekend(BTC)
        breadth=mean(weekend(c) for c in alt)>weekend(ETH) if all(rows[c]['weekend'] for c in alt) else None
        days.append((d,block,[rows[c] for c in active],inputs,strength,breadth))
    write('coverage',coverage)
    return days


def positions(cash,active,mode):
    pos=np.zeros(2+len(active))
    for j,r in enumerate(active,2):
        scale=max(0,1-int(r['risks'])/4) if mode in ('tier','both') else 1
        size=scale*min(1000,.9*cash,.01*cash/float(r['distance']))/6
        w=float(r['btc_weight']) if mode in ('mix','both') else 0
        pos[j]=-size
        pos[0]+=size*w
        pos[1]+=size*(1-w)
    return pos


def account(days,label,mode,fee,skip=()):
    cash=peak=1000.
    dd=0.
    log=[]
    for d,block,active,inputs,strength,breadth in days:
        if d in skip:
            continue
        pos=positions(cash,active,mode)
        gross=abs(pos).sum()
        if not gross:
            continue
        path,paid,exit_price=inputs[label]
        exposure=abs(pos)@path
        equity=cash+pos@(path-1-paid)-fee*(gross+exposure)
        liq=np.flatnonzero(equity<=.05*exposure)
        if len(liq):
            m=liq[0]
            end=equity[m]-.01*exposure[m]
            equity=equity[:m+1]
        else:
            end=cash+pos@(exit_price-1-paid[:,-1])-fee*(gross+abs(pos)@exit_price)
        values=np.r_[peak,cash-2*fee*gross,equity,end]
        peaks=np.maximum.accumulate(values)
        peak=peaks[-1]
        dd=max(dd,max(1-values/peaks))
        log.append(dict(day=d,nominal=gross,btc=pos[0],eth=pos[1],strength=strength,breadth=breadth,
                        net=end-cash,balance=end,liquidated=bool(len(liq))))
        cash=end
        if len(liq) or cash<=0:
            break
    return dict(n=len(log),net=cash-1000,dd=100*dd,liq=any(t['liquidated'] for t in log)),log


def run():
    days=load()
    summary,ledger,rotation=[],[],[]
    for block in ('early','late'):
        sub=[x for x in days if x[1]==block]
        for label in ('utc','futures','europe','us'):
            for mode in MODES:
                info=dict(block=block,clock=label,mode=mode)
                row=info.copy()
                for mult in (1,2):
                    args=(sub,label,mode,.001*mult)
                    full,log=account(*args)
                    omit=[t['day'] for t in sorted(log,key=lambda x:-x['net'])[:5]]
                    stress,trim=account(*args,omit)
                    for n,lines in ((0,log),(5,trim)):
                        ledger.extend(dict(**info,cost=mult,trim=n,**t) for t in lines)
                    if mult==1:
                        row.update(**full,ex5=stress['net'])
                        if mode=='eth':
                            for key in ('strength','breadth'):
                                for flag in (True,False):
                                    vals=[x['net'] for x in log if x[key] is flag]
                                    rotation.append(dict(**info,feature=key,positive=flag,n=len(vals),mean=mean(vals) if vals else None))
                    else:
                        row.update(double=full['net'],double_dd=full['dd'],combined=stress['net'])
                    row['any_liq']=bool(row.get('any_liq') or full['liq'] or stress['liq'])
                if label=='utc' and mode=='eth':
                    reference=row['dd']
                row['passed']=row['n']>=30 and min(row['net'],row['combined'])>0 and not row['any_liq'] and row['dd']<=reference
                summary.append(row)
    write('results',summary)
    write('ledger',ledger)
    write('rotation',rotation)


if __name__=='__main__':
    run()
