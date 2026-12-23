"""Fixed notional transfer test. Missing data never replaced with an alternative coin."""
from collections import Counter,defaultdict
from datetime import datetime,timezone,timedelta
from statistics import median,mean
import csv,gzip,json,math
from collect import signal

def write(file,rows):
    with open(file+'.csv','w') as f:
        out=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        for row in rows:
            out.writerow({k:round(v,8) if isinstance(v,float) else v for k,v in row.items()})

def rate_grid(t,events):
    before=[u for u in events if u[0]<t]
    after=[u for u in events if u[0]>t+14400]
    if not before or not after:raise ValueError('bounds')
    last,i0,r0=before[-1]
    flows={}
    for u,i,r in events:
        if u<t:continue
        if not math.isfinite(r) or i not in (1,2,4,8) or u%900 or (u-last!=i*3600 and not
            (i!=i0 and 0<u-last<i*3600 and u%(3600*i)==0)):raise ValueError('gap')
        if u>t+14400:break
        if u>t:flows[(u-t)//900]=r
        last,i0=u,i
    return r0,flows

def observe(r,btc):
    t,p,b=r['t'],r['p'],r['b']
    assert signal(b) and len(b)==97 and len(p)==17 and min(p)>0
    prev,flows=rate_grid(t,r['rates'])
    dt=datetime.fromtimestamp(t,timezone.utc).date()
    phase=btc[str(dt-timedelta(days=1))]/btc[str(dt-timedelta(days=31))]-1
    rel=b[-1][2]/b[0][2]-r['btc'][1]/r['btc'][0] if all(r['btc']) else None
    oi=r['oi'][1]/r['oi'][0]-1 if all(r['oi']) else None
    acc=b[-1][2]/b[-1][0]-b[-2][2]/b[-2][0]
    vol=b[-1][3]/median(x[3] for x in b[:-1])
    features=dict(relative=rel,vol=vol,oi=oi,funding=prev,rank=r['rank'],accel=acc,btc=phase)
    q=10/p[0]
    paid=0
    path=[]
    for i,x in enumerate(p):
        paid+=q*x*flows.get(i,0)
        gross=q*x-10
        fee=.0007*(10+q*x)
        path.append(gross-fee-paid)
    return dict(block='early' if dt.year<2024 else 'late',month=r['month'],coin=r['coin'],t=t,
                **features,gross=gross,cost=fee,paid=paid,net=path[-1],double=path[-1]-fee,path=path)

def summary(rows):
    a=sorted(r['net'] for r in rows)
    b=sorted(r['double'] for r in rows)
    return dict(n=len(a),net=sum(a),avg=mean(a) if a else None,double=sum(b),
                ex5=sum(a[:-5]) if len(a)>5 else None,stress=sum(b[:-5]) if len(b)>5 else None)

def portfolio(rows):
    changes=defaultdict(float)
    quarterly=Counter()
    for r in rows:
        last=0
        for i,v in enumerate(r['path']):
            changes[r['t']+i*900]+=v-last
            last=v
        quarterly[r['month']]+=last
    equity=peak=1000.
    dd=0
    for t in sorted(changes):
        equity+=changes[t]
        peak=max(peak,equity)
        dd=max(dd,100*(1-equity/peak))
    s=summary(rows)
    assert abs(equity-1000-s['net'])<1e-6
    return dict(**s,dd=dd,positive=sum(v>0 for v in quarterly.values()),
                gross=sum(r['gross'] for r in rows),cost=sum(r['cost'] for r in rows),paid=sum(r['paid'] for r in rows))

def run():
    with open('btc.csv') as f: btc={d:float(v) for d,v in csv.reader(f)}
    with open('months.csv') as f: ids={(m,k,c) for m,*cs in csv.reader(f) for k,c in enumerate(cs,1)}
    assert len(ids)==2000
    obs=[]
    audit=[]
    for i in range(8):
        with gzip.open(f'quarter{i}.gz','rt') as f:
            for r in map(json.loads,f):
                ids.remove((r['month'],r['rank'],r['coin']))
                if r['status']=='signal':
                    try:obs.append(observe(r,btc))
                    except ValueError as exc:r['status']='funding '+str(exc)
                audit.append({k:r[k] for k in ('month','rank','coin','status')})
    assert not ids
    write('audit',audit)
    groups=[]
    accounts=[]
    for block,nq in [('early',8),('late',12)]:
        cohort=[r for r in obs if r['block']==block]
        s=portfolio(cohort)
        accounts.append(dict(block=block,**s,passed=s['n']>=30 and s['stress']>0 and s['positive']>nq/2))
        for key in ('relative','vol','oi','funding','rank','accel','btc','coin','month'):
            buckets=defaultdict(list)
            for r in cohort:
                v=r[key]
                if v is None:label='missing'
                elif key=='btc':label='bull' if v>.05 else 'bear' if v<-.05 else 'flat'
                elif key=='vol':label='high' if v>=3 else 'low'
                elif key=='rank':label='top50' if v<=50 else 'rest'
                elif key=='coin':label=v if v in ('ALGOUSDT','ENAUSDT','ICPUSDT') else 'others'
                elif key=='month':label=v
                else:label='up' if v>0 else 'rest'
                buckets[label].append(r)
            for label,rows in sorted(buckets.items()):
                groups.append(dict(block=block,feature=key,group=label,**summary(rows)))
    write('results',accounts)
    write('groups',groups)
    for r in obs:r.pop('path')
    write('ledger',obs)
if __name__=='__main__':run()
