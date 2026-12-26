"""M19.69–78. Offline replay #2641. No operational interfaces."""
from pathlib import Path
import math,csv,sys
import numpy as np
S=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(S/'m197'))
from study7 import guard,year,read,trade,simulate,metrics,save,audit,timing,M,random_check
from oi8 import series

def decision(b,o,n):
    if len(o)!=6 or not all(math.isfinite(x) and x>0 for x in o) or not 0<=n<=5:
        raise ValueError('incomplete')
    c=lambda k:b[k-1]['close']
    price=b[5]['open']
    allow=c(240)>max(price,c(210)) and o[2]>o[0]
    keys=['oi','both','accel','turn','price_exit','oi_exit']
    if not allow:return dict.fromkeys(keys,240)
    return dict(oi=480,both=480 if n>=3 else 240,
        accel=480 if o[2]/o[1]>o[1]/o[0] else 240,
        turn=480 if o[1]<=o[0]<o[2] else 240,
        price_exit=next((k for k in (300,360,420) if c(k)<price or c(k)<=c(k-30)),480),
        oi_exit=next((k for j,k in enumerate((300,360,420),3) if o[j]<o[j-1]),480))

def run(out):
    guard()
    from scripts.m198_reference.reference import independent
    data,r=read(Path('/tmp/m194'),Path('/tmp/m195/paths'))
    with (S/'m197/signals.csv').open() as f:z={int(x['signal']):x for x in csv.DictReader(f)}
    oi=series(list(data))
    plans={};raw=[];records=[];annual=[];logs=[];book={};walk=[]
    for t,(_,b) in sorted(data.items()):
        x=z[t];o=oi[t];n=int(x['breadth'])
        d=decision(b,o,n)
        if independent(b,o,n)!=d or o[2]/o[0]-1!=float(x['oi']):raise ValueError(t)
        plans[t]=dict(wait=240,combo=int(x['combo']),**d)
        raw.append(dict(signal=t,utc=x['utc'],year=year(t),breadth=n,price=b[239]['close']/b[5]['open']-1,
            oi4=o[2]/o[0]-1,first2=o[1]/o[0]-1,last2=o[2]/o[1]-1,
            extra=float(x['extra']),combo=int(x['combo']),**d))
    for k in plans[min(plans)]:
        for cost in (7,14):
            for lag in ([0] if k=='wait' else [0,1]):
                info=dict(rule=k,bps=cost,lag=lag)
                ts,dd=simulate(data,r,plans,k,cost,lag)
                if cost==7 and not lag:book[k]={x['signal']:x for x in ts}
                logs.extend(ts)
                def report(v):return dict(extensions=sum(x['extended'] for x in v),**metrics(v))
                records.append(dict(**info,dd=dd,**report(ts)))
                for y in range(2022,2027):
                    annual.append(dict(**info,year=y,**report([x for x in ts if x['year']==y])))
                    if y>=2024:
                        # Frozen rules, restart each test year at equal equity. Exclude trades crossing cutoff.
                        sub={t:v for t,v in data.items() if year(t)==y==year(t+481*M)}
                        vs,drop=simulate(sub,r,plans,k,cost,lag)
                        walk.append(dict(**info,year=y,train_end=y-1,dd=drop,**report(vs)))
                        logs.extend(vs)
    from paper_check import check
    check(data,r,oi,book['oi'])
    items=[]
    for x in raw:
        t=x['signal'];a=book['oi'].get(t)
        if not a or not a['extended']:continue
        b=data[t][1]
        earlier=trade(t,b,r,(5,240,240,1.),7,a['notional'])[0]['net']
        fixed={}
        for key in ('both','accel','turn','price_exit','oi_exit'):
            alt=trade(t,b,r,timing(b,key,x[key],0),7,a['notional'])[0]
            fixed[key+'_vs_oi']=alt['net']-a['net']
        items.append(dict(**x,**fixed,notional=a['notional'],net4=earlier,net8=a['net'],difference=a['net']-earlier))
    if len(items)!=26 or abs(sum(x['net'] for x in book['oi'].values())-1013.421556)>1e-5:raise ValueError('M19.64')
    groups=[]
    for price in (-1,1):
        for direction in (-1,1):
            v=[x for x in raw if (x['price']>0)==(price>0) and (x['oi4']>0)==(direction>0)]
            vals=[float(z[x['signal']]['change']) for x in v]
            groups.append(dict(price=price,oi=direction,n=len(v),median_next4=np.median(vals),positive=sum(a>0 for a in vals)))
    tests=[]
    for key in ('oi','both','accel','turn'):
        v=[x for x in raw if (x['combo'] if key=='oi' else x['oi'])==480]
        years=np.array([x['year'] for x in v])
        delta=np.array([x['extra'] for x in v])
        mask=np.array([x[key]==480 for x in v])
        draws=np.random.default_rng(2641).random((10000,len(v)))
        tests.append(dict(rule=key,eligible=len(v),**random_check(years,delta,mask,draws)))
    print('verified',audit(data,r,logs))
    out.mkdir(exist_ok=True,parents=True)
    for name,v in [('signals',raw),('extensions',items),('groups',groups),('accounts',records),('annual',annual),('walk',walk),('random',tests)]:
        save(out/(name+'.csv'),v)
if __name__=='__main__':run(Path(sys.argv[1]))
