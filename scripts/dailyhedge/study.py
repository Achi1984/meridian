"""One shared account per strategy. Offline snapshot only."""
import csv
import gzip
import json
from collections import defaultdict
from datetime import date
import numpy as np


def write(name,rows):
    with open(name+'.csv','w') as f:
        out=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        for row in rows:
            out.writerow({k:round(float(v),8) if isinstance(v,(float,np.floating)) else v for k,v in row.items()})


def validate(w):
    prices,path,rates,oi=w
    if not all(prices):
        return 'execution'
    if len(path) not in (721,13) or not all(path):
        return 'mark'
    past=[r for r in rates if r[0]<=0]
    if not past or past[-1][0]<=-8:
        return 'funding start'
    last,interval,_=past[-1]
    for h,i,_ in rates:
        if h>0:
            if h-last!=i and not (i!=interval and 0<h-last<i and h%i==0):
                return 'funding gap'
            last,interval=h,i
    if 12-last>=interval:
        return 'funding end'
    return ''


def features(r,w):
    rates,oi=w[2:]
    prior=[v for h,_,v in rates if -32<=h<-24]
    growth=oi[1]/oi[0]-1 if len(oi)==2 and all(oi) else None
    risks=[None if growth is None else growth>=.10,prior[-1]<0 if prior else None,
           *[bool(int(r[k])) for k in ('volume','illiquid','accel')]]
    known=None not in risks
    selected=bool(r['dom']=='1' and prior and prior[-1]>=0 and growth is not None and growth>0)
    return risks,known,selected


def load():
    groups=defaultdict(list)
    with open('plan.csv') as f:
        for r in csv.DictReader(f):
            groups[r['day']].append(r)
    windows={}
    for i in range(8):
        with gzip.open(f'legs{i}.gz','rt') as f:
            for d,c,q,p,t,oi in map(json.loads,f):
                assert (d,c) not in windows
                windows[d,c]=[q,p,t,oi]
    with open('supplement.jsonl') as f:
        for d,c,q,p in map(json.loads,f):
            w=windows[d,c]
            assert len(p) in (13,721) and len(q)==2 and len(p)>=len(w[1])
            assert all(not old or old==new for old,new in zip(w[0],q))
            w[:2]=[q,p]
    assert len(groups)==1809 and len(windows)==len(groups)*6
    days,gaps,flags=[],[],[]
    for d,rows in groups.items():
        assert d<'2026-12-01' and [r['rank'] for r in rows]==list('12345')
        coins=['ETHUSDT']+[r['coin'] for r in rows]
        legs=[windows[d,c] for c in coins]
        bad=False
        for c,w in zip(coins,legs):
            reason=validate(w)
            if reason:
                gaps.append(dict(day=d,coin=c,reason=reason))
                bad=True
        if bad:
            continue
        minute=all(len(w[1])==721 for w in legs)
        marks=[]
        paid=[]
        exits=[]
        for prices,path,rates,_ in legs:
            grid=np.array(path if minute or len(path)==13 else path[::60])/prices[0]
            payments=np.zeros(len(grid))
            for h,_,rate in rates:
                if 0<h<=12:
                    k=h*(60 if minute else 1)
                    payments[k]=rate*grid[k]
            marks.append(grid)
            paid.append(payments.cumsum())
            exits.append(prices[1]/prices[0])
        profiles=[]
        for i,r in enumerate(rows,1):
            risks,known,selected=features(r,legs[i])
            veto=known and sum(risks)>=2
            profiles.append((float(r['distance']),known,selected,veto))
            flags.append(dict(day=d,block=r['block'],coin=r['coin'],rank=i,minute=minute,
                              selected=selected,known=known,veto=veto,
                              spike=max(marks[i])>=1.10,
                              **dict(zip(('oi','negative','volume','illiquid','accel'),risks)),
                              net_unit=(exits[0]-exits[i]-paid[0][-1]+paid[i][-1])/2-.001*(1+(exits[0]+exits[i])/2)))
        days.append((d,rows[0]['block'],rows[0]['weekly']=='1',minute,profiles,
                     np.array(marks),np.array(paid),np.array(exits)))
    write('flags',flags)
    if gaps:
        write('gaps',gaps)
    return days


def account(days,k,filtered,rule,fee,omit=()):
    cash=peak=1000.
    dd=0.
    log=[]
    for d,_,_,minute,profiles,marks,paid,exits in days:
        if d in omit:
            continue
        positions=np.zeros(6)
        for i,(dist,known,selected,veto) in enumerate(profiles[:k],1):
            if (filtered and not selected) or (rule!='base' and not known) or (rule=='veto' and veto):
                continue
            positions[i]=-min(1000,.9*cash,.01*cash/dist)/(2*k)
        positions[0]=-sum(positions[1:])
        if not positions[0]:
            continue
        absolute=abs(positions)
        start=cash-fee*absolute.sum()
        exposure=absolute@marks
        curve=start+positions@(marks-1-paid)-fee*exposure
        liq=np.flatnonzero(curve<=.05*exposure)
        if len(liq):
            j=liq[0]
            end=curve[j]-.01*exposure[j]
            curve=curve[:j+1]
            elapsed=int(j)*(1 if minute else 60)
        else:
            end=start+positions@(exits-1-paid[:,-1])-fee*(absolute@exits)
            elapsed=720
        path=np.r_[peak,cash-fee*2*absolute.sum(),curve,end]
        peaks=np.maximum.accumulate(path)
        peak=peaks[-1]
        dd=max(dd,float(np.max(1-path/peaks)))
        log.append(dict(day=d,nominal=absolute.sum(),slots=np.count_nonzero(positions[1:]),
                        minute=minute,elapsed=elapsed,liq=bool(len(liq)),net=end-cash,balance=end))
        cash=end
        if len(liq) or cash<=0:
            break
    return dict(n=len(log),net=cash-1000,dd=dd*100,liquidations=sum(t['liq'] for t in log)),log


def run():
    days=load()
    summary,ledger=[],[]
    for block in ('early','late'):
        for family in ('all','filtered'):
            for freq in ('weekly','daily'):
                subset=[x for x in days if x[1]==block and (x[2] or freq=='daily')]
                for k in (1,3,5):
                    for rule in ('base','known','veto'):
                        key=dict(block=block,family=family,freq=freq,k=k,rule=rule)
                        row=dict(**key,available=len(subset),minute=sum(x[3] for x in subset))
                        for mult in (1,2):
                            args=(subset,k,family=='filtered',rule,.001*mult)
                            full,log=account(*args)
                            skip=[t['day'] for t in sorted(log,key=lambda x:-x['net'])[:5]]
                            trimmed,log2=account(*args,skip)
                            for n,lines in [(0,log),(5,log2)]:
                                ledger.extend(dict(**key,cost=mult,trim=n,**t) for t in lines)
                            if mult==1:
                                row.update(**full,ex5=trimmed['net'])
                            else:
                                row.update(double=full['net'],double_dd=full['dd'],combined=trimmed['net'])
                            row['any_liq']=bool(row.get('any_liq') or full['liquidations'] or trimmed['liquidations'])
                        if freq=='weekly' and k==1 and rule=='base':
                            ref=row['dd']
                        row['passed']=row['n']>=30 and min(row['net'],row['combined'])>0 and not row['any_liq'] and row['dd']<=ref
                        summary.append(row)
    write('results',summary)
    write('ledger',ledger)


if __name__=='__main__':
    run()
