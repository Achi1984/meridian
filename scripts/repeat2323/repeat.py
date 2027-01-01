"""Exploratory #2323, standard library only. Run in this directory."""
import csv
from collections import Counter, defaultdict
from datetime import datetime, timezone
from math import isclose, isfinite
from statistics import mean

MONTHS = [f'{year}-{month:02}' for year in range(2022,2027) for month in (1,4,7,10)]
RULES = ('all','ALGO','history','repeat','features','combined')

def load():
    rows=[]
    for month in MONTHS:
        seen=set()
        with open(f'data/{month}.csv') as f:
            for r in csv.DictReader(f):
                assert r['month']==month and r['coin'] not in seen
                seen.add(r['coin'])
                for k,v in r.items():
                    if k not in ('block','month','coin'):
                        r[k]=float(v) if v else None
                        assert r[k] is None or isfinite(r[k])
                dt=datetime.fromtimestamp(r['t'],timezone.utc)
                assert dt.strftime('%Y-%m')==month and 3<=dt.day<=9
                assert isclose(r['net'],r['gross']-r['cost']-r['paid'],abs_tol=1e-10)
                assert isclose(r['double'],r['net']-r['cost'],abs_tol=1e-10)
                assert abs(r['p16']-r['net'])<1e-9
                rows.append(r)
    assert len(rows)==1699
    return rows

def signals(r):
    return dict(relative=r['relative'] is not None and r['relative']>0,
                liquidity=r['rank']<=50,volume=r['vol']>=3,
                oi=r['oi'] is not None and r['oi']>0,phase=r['btc']>=-.05)

def classify(rows):
    past=defaultdict(list)
    for m in MONTHS:
        current=[r for r in rows if r['month']==m]
        for r in current:
            prev=past[r['coin']]
            r['prior']=len(prev)
            r['prior_avg']=mean(prev) if prev else None
            repeat=len(prev)>=2 and r['prior_avg']>0
            r['score']=sum(signals(r).values())
            features=r['score']>=3
            r['pick']=dict(all=True,ALGO=r['coin']=='ALGOUSDT',history=len(prev)>=2,
                           repeat=repeat,features=features,combined=repeat and features)
        for r in current:
            past[r['coin']].append(r['net'])

def drawdown(rows):
    changes=defaultdict(float)
    for r in rows:
        last=0
        for k in range(17):
            value=r[f'p{k}']
            changes[r['t']+900*k]+=value-last
            last=value
    peak=equity=1000
    dd=0
    for _,change in sorted(changes.items()):
        equity+=change
        peak=max(peak,equity)
        dd=max(dd,100*(1-equity/peak))
    assert abs(equity-1000-sum(r['net'] for r in rows))<1e-6
    return dd

def stats(rows):
    n=len(rows)
    a=sorted(r['net'] for r in rows)
    b=sorted(r['double'] for r in rows)
    return dict(n=n,net=sum(a),average=mean(a) if n else None,double=sum(b),
                ex5=sum(a[:-5]) if n>5 else None,both=sum(b[:-5]) if n>5 else None)

def analyse(rows,months):
    full=drawdown(rows)
    summary=[]
    for rule in RULES:
        selected=[r for r in rows if r['pick'][rule]]
        count=Counter(r['month'] for r in selected)
        quarterly=Counter()
        for r in selected:
            quarterly[r['month']]+=r['net']
        control=sum(count[m]*mean(r['net'] for r in rows if r['month']==m) for m in months)
        dd=drawdown(selected)
        s=stats(selected)
        wins=sum(v>0 for v in quarterly.values())
        passed=(s['n']>=30 and wins>len(months)/2 and s['net']>max(control,0)
                and s['both']>0 and dd<=full)
        summary.append(dict(block=months[0],rule=rule,**s,dd=dd,control=control,
                            positive=wins,active=len(count),passed=passed))
    return summary

def groups(rows,block):
    buckets=defaultdict(list)
    for r in rows:
        labels=signals(r)
        for key in ('relative','oi'):
            if r[key] is None: labels[key]='missing'
        labels.update(accel=r['accel']>0,market='bull' if r['btc']>.05 else
                      'bear' if r['btc']<-.05 else 'flat',
                      previous='few' if r['prior']<2 else 'positive' if r['pick']['repeat'] else 'other')
        for k,v in labels.items():
            buckets[k,str(v)].append(r)
    return [dict(block=block,feature=k,group=v,**stats(b)) for (k,v),b in sorted(buckets.items())]

def write(name,rows):
    with open(name+'.csv','w') as f:
        out=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        for r in rows:
            out.writerow({k:round(v,8) if isinstance(v,float) else v for k,v in r.items()})

if __name__=='__main__':
    rows=load()
    classify(rows)
    results,detail=[],[]
    for months in (MONTHS[:8],MONTHS[8:]):
        sub=[r for r in rows if r['month'] in months]
        results.extend(analyse(sub,months))
        detail.extend(groups(sub,months[0]))
    write('results',results)
    write('groups',detail)
    write('selection',[dict(month=r['month'],coin=r['coin'],prior=r['prior'],avg=r['prior_avg'],
                            score=r['score'],net=r['net'],combined=r['pick']['combined'])
                       for r in rows if r['pick']['repeat']])
