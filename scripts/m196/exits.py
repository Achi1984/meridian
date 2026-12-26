"""M19.49-58, frozen in #2630. Only historical replay."""
from pathlib import Path
import sys
from datetime import datetime, timezone
from statistics import median
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'m195'))
from study import M, guard, read, save, evaluate, metrics
TIMES=(10,15,20,30)
def rules(b):
    def close(n):return b[n-1]['close']
    def weak(k,entry):
        return close(k)<b[entry]['open'] and close(k)<=close(k-5)
    x={f'e{k}':k if weak(k,0) else 240 for k in TIMES}
    x['delay']=25 if weak(25,5) else 240
    x['extend']=480 if close(240)>max(b[0]['open'],close(210)) else 240
    x['protect']=next((k for k in range(30,240,5) if b[0]['open']<close(k)<=close(k-5)
                       and close(k-5)>close(k-10)),240)
    return x

def schedule(b,x,rule,latency):
    start=5 if rule in ('delay','wait') else 0
    k=x[rule]
    # The 240m fallback of extend is itself conditional on the close.
    if k<240 or (rule=='extend' and k==240):k+=latency
    def liquid(i):
        while b[i]['volume']<=0:i+=1
        return i
    first=liquid(k)
    if rule=='half' and first<240:return start,first,liquid(240),.5
    return start,first,first,1.

def trade(t,b,r,s,bps,size):
    start,first,end,fraction=s
    path=[0.]*(end+1)
    row=dict(signal=t,entry=t+start*M,first=first,end=end,fraction=fraction,notional=size,bps=bps,
             net=0.,fees=0.,gross=0.,funding=0.,missing=0)
    for k,w in [(first,fraction),(end,1-fraction)]:
        if w==0:continue
        leg,marks=evaluate(t,b,r,[(start,b[start]['open'],1.)],1,k,bps,size*w)
        for key in ('net','gross','fees','funding'):row[key]+=leg[key]
        for j in range(start,end+1):path[j]+=marks[min(j,k)]
    return row,path

def account(data,r,plans,rule,bps,latency):
    cash=peak=1000.
    free=dd=0
    logs=[]
    for t,(_,b) in sorted(data.items()):
        s=schedule(b,plans[t],rule,latency)
        if t+s[0]*M<free:continue
        row,path=trade(t,b,r,s,bps,min(cash,1000.))
        for v in path:
            peak=max(peak,cash+v)
            dd=max(dd,1-(cash+v)/peak)
        cash+=row['net']
        free=t+s[2]*M
        logs.append(dict(rule=rule,latency=latency,**row))
    return dict(rule=rule,bps=bps,latency=latency,dd_pct=round(dd*100,4),**metrics(logs)),logs

def paired(data,r,plans,rule,control,bps,latency):
    rows=[]
    for a in control:
        t=a['signal']
        b=data[t][1]
        s=schedule(b,plans[t],rule,latency)
        v,_=trade(t,b,r,s,bps,a['notional'])
        rows.append((a,v))
    changed=[(a,v) for a,v in rows if a['end']!=v['first']]
    return dict(changed=len(changed),large_cut=sum(a['net']>=.02*a['notional'] for a,v in changed),
        winner_cut=sum(a['net']>0 for a,v in changed),loss_cut=sum(a['net']<=0 for a,v in changed),
        losses_improved=sum(a['net']<=0 and v['net']>a['net'] for a,v in changed),
        winner_delta=round(sum(v['net']-a['net'] for a,v in changed if a['net']>0),6),
        loss_delta=round(sum(v['net']-a['net'] for a,v in changed if a['net']<=0),6))

def run(root,paths,out):
    guard()
    from scripts.m196_reference.reference import independent
    from flow import flows
    from audit import audit
    data,r=read(root,paths)
    f=flows(root,list(data))
    plans={}
    for t,(_,b) in data.items():
        x=rules(b)
        if x!=independent(b):raise ValueError(t)
        x.update(fixed8=480,base=240,wait=240,half=x['protect'],
                 no_buy=x['e20'] if f[t,20]['perp']<=.5 else 240,
                 persistent=x['e20'] if not f[t,20]['easing'] else 240)
        plans[t]=x
    accounts=[];logs=[];annual=[]
    for bps in (7,14):
        controls={key:account(data,r,plans,key,bps,0)[1] for key in ('base','wait')}
        if bps==7:base={v['signal']:v for v in controls['base']}
        for key in next(iter(plans.values())):
            for latency in ([0] if key in (*controls,"fixed8") else [0,1]):
                a,ts=account(data,r,plans,key,bps,latency)
                logs.extend(ts)
                control=controls['wait' if key in ('delay','wait') else 'base']
                old={v['signal'] for v in control}
                new={v['signal'] for v in ts}
                a.update(added=len(new-old),skipped=len(old-new),**paired(data,r,plans,key,control,bps,latency))
                accounts.append(a)
                for year in range(2022,2027):
                    bucket=[v for v in ts if datetime.fromtimestamp(v['entry']/1000,timezone.utc).year==year]
                    annual.append(dict(rule=key,bps=bps,latency=latency,year=year,**metrics(bucket)))
    assert len(base)==115 and abs(sum(v['net'] for v in base.values())-572.068714)<1e-5
    panels=[];groups=[]
    for t,(_,b) in data.items():
        a=base.get(t)
        group='blocked' if not a else 'large' if a['net']>=.02*a['notional'] else 'small' if a['net']>0 else 'loss'
        p=b[0]['open']
        for k in TIMES:
            panels.append(dict(signal=t,group=group,minute=k,change=b[k-1]['close']/p-1,
                high=max(v['high'] for v in b[:k])/p-1,low=min(v['low'] for v in b[:k])/p-1,
                weak=plans[t]['e'+str(k)]==k,**f[t,k]))
    for k in TIMES:
        for group in ('all','large','small','loss','blocked'):
            v=[a for a in panels if a['minute']==k and (group=='all' or a['group']==group)]
            groups.append(dict(minute=k,group=group,n=len(v),**{key:round(median(a[key] for a in v),7)
                for key in ('change','high','low','perp','spot')},**{key:sum(a[key]>.5 for a in v)
                for key in ('weak','easing')},
                perp_buy=sum(a['perp']>.5 for a in v),spot_buy=sum(a['spot']>.5 for a in v)))
    # Exploratory, independent nominal signal returns, not a portfolio.
    from study import START
    block=np.array([(t-START)//(28*1440*M) for t in data])
    n=max(block)+1
    weights=np.random.default_rng(2630).multinomial(n,[1/n]*n,20000)
    denom=weights@np.bincount(block,minlength=n)
    extra=[]
    for rule,control in [('e20','base'),('no_buy','base'),('extend','base'),('extend','fixed8'),('delay','wait')]:
        changes=[]
        for t,(_,b) in data.items():
            def pnl(key):return trade(t,b,r,schedule(b,plans[t],key,0),7,1000.)[0]['net']
            changes.append(pnl(rule)-pnl(control))
        means=weights@np.bincount(block,weights=changes,minlength=n)/np.where(denom>0,denom,np.nan)
        lo,hi=np.nanpercentile(means,[2.5,97.5])
        extra.append(dict(rule=rule,control=control,mean=np.mean(changes),low=lo,high=hi))
    print('verified',audit(data,r,logs))
    review=[]
    for t,(_,b) in data.items():
        a=base.get(t)
        x=dict(utc=datetime.fromtimestamp(t/1000,timezone.utc).isoformat(),signal=t,
               size=a['notional'] if a else '',base_net=a['net'] if a else '')
        for key in ('e20','no_buy','extend','fixed8'):
            s=schedule(b,plans[t],key,0)
            x[key+'_minute']=s[1]
            x[key+'_delta']=round(trade(t,b,r,s,7,a['notional'])[0]['net']-a['net'],6) if a else ''
            x[key+'_account']=next((round(v['net'],6) for v in logs if v['rule']==key
                and v['bps']==7 and v['latency']==0 and v['signal']==t),'')
        review.append(x)
    out.mkdir(parents=True,exist_ok=True)
    for name,v in [('review',review),('bootstrap',extra),('accounts',accounts),('annual',annual),('panels',panels),('groups',groups),('journal',logs)]:
        save(out/(name+'.csv'),v)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
