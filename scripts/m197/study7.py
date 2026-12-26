"""Frozen #2635. Historical signals only."""
from pathlib import Path
import math,sys
import numpy as np
from datetime import datetime,timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'m196'))
from exits import read,save,trade,metrics,guard,M
from audit import audit
def year(t):return datetime.fromtimestamp(t/1000,timezone.utc).year
def decisions(b):
    def c(k):return b[k-1]['close']
    def hold(i):return 480 if c(240)>max(b[i]['open'],c(210)) else 240
    end=hold(5)
    if end==480:
        values=[b[0]['open']]+[c(i) for i in range(1,241)]
        sigma=math.sqrt(sum(math.log(y/x)**2 for x,y in zip(values,values[1:])))
        high=c(240)
        for k in range(241,480):
            high=max(high,c(k))
            if math.log(high/c(k))>=sigma:
                end=k
                break
    return dict(extend=hold(0),combo=hold(5),trail=end)

def plan(d,z):
    gates=dict(trend=min(z['btc'],z['eth'])>0,perp=z['perp']>.5,spot=z['spot']>.5,
               breadth=z['breadth']>=3,strong=z['algo']>z['median'],oi=z['oi']>0,funding=z['funding']<=0)
    return dict(base=240,wait=240,**d,**{k:d['combo'] if flag else 240 for k,flag in gates.items()})

def timing(b,key,k,latency):
    i=0 if key in ('base','extend') else 5
    j=k+(latency if k<480 and key not in ('base','wait') else 0)
    while b[j]['volume']<=0:j+=1
    return i,j,j,1.

def simulate(data,r,p,key,cost,lat):
    cash=peak=1000.
    free=dd=0
    logs=[]
    for t,(_,b) in sorted(data.items()):
        s=timing(b,key,p[t][key],lat)
        if t+s[0]*M<free:continue
        row,marks=trade(t,b,r,s,cost,min(1000.,cash))
        for x in marks:
            peak=max(peak,cash+x)
            dd=max(dd,1-(cash+x)/peak)
        cash+=row['net']
        free=t+s[2]*M
        logs.append(dict(rule=key,latency=lat,year=year(t),extended=p[t][key]>240,**row))
    return logs,dd*100

def random_check(years,delta,mask,weights):
    # Stratified random assignments among eligible raw signals, no portfolio.
    sims=np.zeros(10000)
    for yr in np.unique(years):
        ix=np.flatnonzero(years==yr)
        count=int(mask[ix].sum())
        if count:
            chosen=np.argsort(weights[:,ix],axis=1)[:,:count]
            sims+=delta[ix][chosen].sum(axis=1)
    actual=delta[mask].sum()
    return dict(n=int(mask.sum()),actual=actual,random_mean=sims.mean(),p=(1+sum(sims>=actual-1e-9))/10001)

def run(out):
    guard()
    from market import market
    from interest import interest
    from scripts.m197_corrected.reference import independent
    data,r=read(Path('/tmp/m194'),Path('/tmp/m195/paths'))
    times=sorted(data)
    m=market(times)
    oi=interest(times)
    p={};signals=[]
    for t in times:
        _,b=data[t]
        z={**m[t],**oi[t]}
        d=decisions(b)
        if d!=independent(b):raise ValueError((t,d,independent(b)))
        p[t]=plan(d,z)
        def value(key):
            return trade(t,b,r,timing(b,key,p[t][key],0),7,1000.)[0]['net']
        a=b[240]['open']
        h=max(q['high'] for q in b[240:480])
        end=b[timing(b,'combo',480,0)[1]]['open']
        signals.append(dict(signal=t,utc=datetime.fromtimestamp(t/1000,timezone.utc).isoformat(),
            **z,**d,extra=value('combo')-value('wait'),peak=h/a-1,change=end/a-1,giveback=end/h-1))
    records=[];annual=[];logs=[];book={};review=[]
    for cost in (7,14):
        for key in p[times[0]]:
            for lat in ([0] if key in ('base','wait') else [0,1]):
                ts,dd=simulate(data,r,p,key,cost,lat)
                logs.extend(ts)
                info=dict(rule=key,bps=cost,lag=lat)
                records.append(dict(**info,dd=dd,extensions=sum(x['extended'] for x in ts),**metrics(ts)))
                if cost==7 and not lat:book[key]={x['signal']:x for x in ts}
                for y in range(2022,2027):
                    v=[x for x in ts if x['year']==y]
                    annual.append(dict(**info,year=y,extensions=sum(x['extended'] for x in v),**metrics(v)))
    for k,target in [('base',572.068714),('extend',815.422906),('wait',650.826699)]:
        assert abs(sum(v['net'] for v in book[k].values())-target)<1e-5
    for control,key in [('base','extend'),('wait','combo')]:
        for t in times:
            a=book[control].get(t)
            v=book[key].get(t)
            if not (a or v):continue
            b=data[t][1]
            same=trade(t,b,r,timing(b,key,p[t][key],0),7,a['notional'])[0] if a else None
            delta=(v['net'] if v else 0)-(a['net'] if a else 0)
            fixed=same['net']-a['net'] if a else 0
            review.append(dict(rule=key,year=year(t),utc=datetime.fromtimestamp(t/1000,timezone.utc).isoformat(),
                signal=t,control=a['net'] if a else '',actual=v['net'] if v else '',extended=int(bool(v and v['extended'])),
                delta=delta,fixed=fixed,other=delta-fixed,fees=same['fees']-a['fees'] if a else 0,
                funding=same['funding']-a['funding'] if a else 0))
    subset=[x for x in signals if x['combo']==480]
    years=np.array([year(x['signal']) for x in subset])
    delta=np.array([x['extra'] for x in subset])
    draws=np.random.default_rng(2635).random((10000,len(subset)))
    checks=[]
    for key in ('trend','perp','spot','breadth','strong','oi','funding'):
        mask=np.array([p[x['signal']][key]==480 for x in subset])
        checks.append(dict(rule=key,**random_check(years,delta,mask,draws)))
    print('verified',audit(data,r,logs))
    out.mkdir(exist_ok=True,parents=True)
    for name,v in [('signals',signals),('accounts',records),('annual',annual),('review',review),('random',checks),('journal',logs)]:
        save(out/(name+'.csv'),v)
if __name__=='__main__':run(Path(sys.argv[1]))
