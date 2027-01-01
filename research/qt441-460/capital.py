"""One budget across exits. All weights determined before execution."""
import pandas as pd
from math import isfinite,fsum
from pathlib import Path

def weight(hist):
    if any(not isfinite(x) or x<=-1 for x in hist):
        raise ValueError('invalid history')
    n=len(hist)
    if n<30 or fsum(hist)<=0:
        return 0.
    lo,hi=0.,1.
    for _ in range(55):
        f=(lo+hi)/2
        if fsum(r/(1+f*r) for r in hist)>0:
            lo=f
        else:
            hi=f
    return lo*n/(4*(n+30))

def account(g,split,ref=None):
    k=fixed=peak=fp=1000.
    dd=fd=0.
    history=[]
    records=[]
    for t,b in g.groupby('start',sort=True):
        a,=b[b.h==120].itertuples()
        z,=b[b.h==240].itertuples()
        if a.kind!=z.kind or (a.kind!='skip' and a.fill!=z.fill):
            raise ValueError(t)
        prior=[v for end,v in history if end<t]
        w=weight(prior)
        if ref and abs(ref(prior)-w)>1e-9:
            raise ValueError('Kelly mismatch')
        status='blocked' if history and history[-1][0]>t else a.kind
        amount=0.
        if status not in ('blocked','skip'):
            r=(a.pnl+z.pnl)/2000 if split else a.pnl/1000
            amount=min(k,1000)*w
            k+=amount*r
            fixed+=min(fixed,1000)*.25*r
            history.append((z.end if split else a.end,r))
            peak=max(peak,k)
            fp=max(fp,fixed)
            dd=max(dd,1-k/peak)
            fd=max(fd,1-fixed/fp)
        records.append(dict(start=t,status=status,n=len(prior),weight=w,amount=amount,kelly=k,fixed=fixed))
    return records,dict(filled=len(history),blocked=sum(x['status']=='blocked' for x in records),
        active=sum(x['amount']>0 for x in records),kelly=k,dd_pct=100*dd,fixed=fixed,fixed_dd_pct=100*fd)

def run(ref=None):
    df=pd.read_csv(Path('../btc161-170/events.csv'),parse_dates=['start','end','fill'])
    up=df[df.state==1]
    if len(up)!=62*4*2*2 or up.duplicated(['mode','h','cost','start']).any():
        raise ValueError('incomplete')
    totals=[]
    trace=[]
    for (mode,cost),g in up.groupby(['mode','cost']):
        for split in (False,True):
            key=dict(mode=mode,cost=cost,book='pair' if split else '120')
            rows,result=account(g,split,ref)
            totals.append(dict(**key,**result))
            trace.extend(dict(**key,**r) for r in rows)
    if not ref:
        pd.DataFrame(totals).to_csv('accounts.csv',index=False,float_format='%.10g')
        pd.DataFrame(trace).to_csv('trace.csv',index=False,float_format='%.10g')

if __name__=='__main__':
    run()
