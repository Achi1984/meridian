"""Frozen #2625. Pure simulation from immutable public historical inputs."""
from datetime import datetime,timezone
from pathlib import Path
from statistics import median,mean
import json,sys,math,csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'m194'))
from algo import guard,settle,save,load,select,candidates,pressure,START,END,STEP,trim,metrics
M=60000
CUT=1704067200000
def describe(b,prev):
    p=b[0]['open']
    first=b[:5]
    high=max(q['high'] for q in first)
    low=min(q['low'] for q in first)
    last=first[-1]['close']
    volume=sum(q['volume'] for q in first)
    peak=max(range(240),key=lambda j:b[j]['high'])
    trough=min(range(240),key=lambda j:b[j]['low'])
    fills=[]
    for factor in (.995,.99):
        fills.append(next((k for k,q in enumerate(first) if q['volume']>0 and q['low']<p*factor),None))
    return dict(mfe=b[peak]['high']/p-1,mae=b[trough]['low']/p-1,peak=peak+1,trough=trough+1,
        up=last>p,down=last<p,recover=low<p<last,upper=high>low and last>=low+.75*(high-low),
        volume=3*volume>prev['volume'],fail=last<prev['low'],fills=fills,
        first5=last/p-1,low5=low/p-1,high5=high/p-1,volume_ratio=3*volume/prev['volume'] if prev['volume'] else None)

def read(root,paths):
    guard()
    b,r,start=load(root)
    sig=select(candidates(b),*pressure(root))
    result={}
    for i,side in sig.items():
        t=b[i]['time']
        if side!=1 or t<start+100*STEP or t+16*STEP>=END:continue
        guard(t,t+720*M)
        v=json.loads((paths/f'{t}.json').read_text())
        if [q['time'] for q in v]!=list(range(t,t+721*M,M)):raise ValueError('grid')
        d=describe(v,b[i-1])
        def rv(j):
            return sum(math.log(b[x]['close']/b[x-1]['close'])**2 for x in range(j-96,j))
        d['rv_pct']=100*math.sqrt(rv(i))
        d['volatile']=rv(i)>mean(rv(i-96*k) for k in range(1,8))
        result[t]=(d,v)
    if len(result)!=123:raise ValueError('coverage')
    return result,r

def orders(d,b,variant,lag):
    if variant in ('limit','ladder'):
        n=1 if variant=='limit' else 2
        return [(m,b[0]['open']*f,1/n) for m,f in zip(d['fills'][:n],(.995,.99)) if m is not None]
    return [(lag,b[lag]['open'],1.)]

def evaluate(t,b,r,fills,side,end,bps,budget):
    if not fills or end<=max(m for m,p,w in fills):raise ValueError('orders')
    exit_time=t+M*end
    guard(t,exit_time)
    due=[j for j in range(1,end+1) if (t+j*M)%(32*STEP)==0]
    events=[(t+j*M,b[j]['open'],r[t+j*M]) for j in due]
    legs=[]
    path=[0.]*(end+1)
    for m,px,w in fills:
        qty=budget*w/px
        entry=t+M*m
        values=settle(side,qty,entry,exit_time,px,b[end]['open'],events,bps)
        legs.append(values)
        financing=0
        for j in range(m,end):
            at=t+j*M
            if j>m and at in r:financing-=side*qty*b[j]['open']*r[at]
            # Do not mark a passive intraminute fill at a preceding open.
            mark=px if j==m else b[j]['open']
            path[j]+=side*qty*(mark-px)+financing-qty*px*bps/1e4
    gross,fees,funding,net=(sum(x) for x in zip(*legs))
    path[end]=net
    return dict(signal=t,entry=t+M*min(m for m,p,w in fills),exit=exit_time,side=side,legs=len(fills),
        notional=budget*sum(w for m,p,w in fills),net=net,gross=gross,fees=fees,funding=funding,missing=0),path

def simulate(data,r,variant,bps,lag=0,end=240,side=1,liquid=False):
    guard()
    cash=peak=1000.
    free=dd=blocked=unfilled=eligible=0
    ts=[]
    for t,(d,b) in sorted(data.items()):
        if variant not in ('base','limit','ladder') and not d[variant]:continue
        eligible+=1
        decision=t+(0 if variant in ('limit','ladder') else lag*M)
        if decision<free:
            blocked+=1
            continue
        fills=orders(d,b,variant,lag)
        if not fills:
            unfilled+=1
            continue
        if cash<=0:raise ValueError('insolvent')
        stop=end
        while liquid and not b[stop]['volume']:stop+=1
        row,path=evaluate(t,b,r,fills,side,stop,bps,min(cash,1000.))
        for v in path:
            peak=max(peak,cash+v)
            dd=max(dd,1-(cash+v)/peak)
        ts.append(row)
        cash+=row['net']
        free=row['exit']
    return dict(variant=variant,side=side,bps=bps,lag=lag,end=end,eligible=eligible,blocked=blocked,
        unfilled=unfilled,single=sum(x['legs']==1 for x in ts),dd_open_pct=round(dd*100,5),
        before2024=round(sum(x['net'] for x in ts if x['entry']<CUT),5),**metrics(ts)),ts

def features(data,r,base):
    bytime={x['signal']:x for x in base}
    samples=[]
    for t,(d,b) in sorted(data.items()):
        v={k:x for k,x in d.items() if k!='fills'}
        v.update(fill05=d['fills'][0],fill10=d['fills'][1])
        for k in range(1,6):
            v[f'ret{k}']=b[k-1]['close']/b[0]['open']-1
            v[f'vol{k}']=b[k-1]['volume']
        for k in (0,5,6):
            a,_=evaluate(t,b,r,[(k,b[k]['open'],1.)],1,240,7,1000)
            v[f'net{k}']=a['net']
        x=bytime.get(t)
        category='blocked' if not x else ('large' if x['net']>=.02*x['notional'] else 'small' if x['net']>0 else 'loss')
        samples.append(dict(utc=datetime.fromtimestamp(t/1000,timezone.utc).isoformat(),signal=t,
            group=category,account_net=x['net'] if x else '',**v))
    return samples

def run(root,paths,out):
    data,r=read(root,paths)
    out.mkdir(exist_ok=True,parents=True)
    records,logs=[],[]
    def add(*args):
        d,ts=simulate(data,r,*args)
        idx=len(records)
        alt,_=simulate(data,r,*args,liquid=True)
        records.append(dict(id=idx,**d,zero_exits=sum(not data[x['signal']][1][d['end']]['volume'] for x in ts),
                            next_volume_net=alt['net'],next_volume_no5w=alt['no5w']))
        logs.extend(dict(id=idx,**x) for x in ts)
        return ts
    for cost in (7,14):
        ts=add('base',cost)
        if cost==7:base=ts
        for duration in (30,60,120,480,720):add('base',cost,0,duration)
        add('volatile',cost)
        for lag in (5,6):
            add('base',cost,lag,240)
            for variant in ('base','up','down','recover','upper','volume'):
                add(variant,cost,lag,240+lag)
            for variant in ('fail','down'):add(variant,cost,lag,240+lag,-1)
        for variant in ('limit','ladder'):add(variant,cost)
    if len(base)!=115 or abs(sum(x['net'] for x in base)-572.068714)>.00001: raise ValueError('M19.29')
    samples=features(data,r,base)
    stats=[]
    for label in ('large','small','loss','blocked'):
        group=[x for x in samples if x['group']==label]
        stats.append(dict(group=label,n=len(group),**{k:round(median(x[k] for x in group),6) for k in
            ('mfe','mae','peak','trough','first5','low5','high5','volume_ratio','rv_pct')},
            **{k:sum(x[k] for x in group) for k in ('up','recover','upper','volume','volatile','fail')}))
    for name,d in [('accounts',records),('journal',logs),('signals',samples),('groups',stats)]:save(out/(name+'.csv'),d)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
