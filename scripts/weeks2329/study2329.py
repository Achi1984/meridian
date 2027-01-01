"""Run from frozen #2328 directory, with inputs as documented."""
import json,gzip,math
from datetime import date,timedelta
from pathlib import Path
import pandas as pd
import numpy as np
from risk import prepare,week
from select30 import EXCLUDED

DAY=timedelta(days=1)
END=date(2026,12,1)
cuts=[7,14,30,60,90]
def band(age):
    return next((f'<{t}' for t in cuts if age<t),'90+')

def inputs():
    x=pd.concat([pd.read_csv(f'days{i}.csv',header=None,names=['coin','d','o','c','v']) for i in range(8)])
    missing=x[x.d=='missing']
    x=x[x.d<'2026-12-01'].copy()
    x.d=pd.to_datetime(x.d).dt.date
    x.o=x.o.astype(float)
    assert not x.duplicated(['coin','d']).any()
    daily={c:dict(zip(a.d,zip(a.o,a.c,a.v))) for c,a in x.groupby('coin')}
    aux={}
    for i in range(8):
        with gzip.open(f'legs{i}.gz','rt') as f:
            for d,c,_,_,rates,oi in map(json.loads,f):
                if d<'2026-12' and c!='ETHUSDT':
                    prior=[r for h,interval,r in rates if -24<=h<0]
                    aux[c,date.fromisoformat(d)]=(100*(oi[1]/oi[0]-1) if all(oi) else None,
                            1e4*prior[-1] if prior else None)
    # A missing month BEFORE the first observed trade makes age uncertain.
    suspect={c for c,p in zip(missing.coin,missing.o) if c in daily and p[-11:-4]<str(min(daily[c]))[:7]}
    return daily,aux,suspect

def features(c,d):
    a=daily[c]
    age=(d-min(a)).days
    label='unknown' if c in suspect or (min(a)==date(2021,10,1) and age<90) else band(age)
    days=[a.get(d-i*DAY) for i in range(2,9)]
    vol=impact=move=None
    if all(days):
        vol=np.mean([v for o,k,v in days])/1e6
        impact=np.mean([abs(k/o-1)*1e10/v for o,k,v in days])
        move=100*(days[0][1]/days[-1][0]-1)
    oi,fund=aux.get((c,d),(None,None))
    b=daily['BTCUSDT']
    btc=100*(b[d-DAY][0]/b[d-31*DAY][0]-1)
    return dict(bucket=label,volM=vol,amihud=impact,move=move,oi=oi,fundingBP=fund,btc=btc,
                phase='up' if btc>5 else 'down' if btc< -5 else 'flat')

def signals(c,d,s):
    a=daily[c]
    q=[a.get(d-i*DAY) for i in range(1,62)]
    return dict(base=True,
        breakout=bool(all(q[:21]) and all(s*(q[0][0]-v[0])>0 for v in q[1:21])),
        momentum=bool(all(q) and s*(q[0][0]-q[60][0])>0))

def ledger():
    groups,_=prepare()
    rows=[]
    for (block,side),weeks in groups.items():
        for day,legs,pos in weeks:
            d=date.fromisoformat(day)
            assert d+5*DAY<END
            for leg,p in zip(legs[1:],pos['base'][1:],strict=True):
                c=leg[0]
                r=dict(day=day,coin=c,side=side,block=block,**features(c,d),**signals(c,d,leg[1]))
                for fee,key in [(.001,'net'),(.002,'double')]:
                    path,parts=week(1000,[legs[0],leg],[-p,p],fee)
                    r[key]=path[-1]
                    if key=='net': r.update(parts)
                rows.append(r)
    return pd.DataFrame(rows)

def boot(w,start,end,gaps=()):
    grid=pd.date_range(start,end,freq='W-MON')
    values=w.reindex(grid.strftime('%Y-%m-%d'),fill_value=0).to_numpy()
    assert len(grid)>=len(w) and set(w.index)<=set(grid.strftime('%Y-%m-%d'))
    values=values.astype(float)
    values[grid.strftime("%Y-%m-%d").isin(gaps)]=np.nan
    n=len(values)
    i=np.random.default_rng(2329).integers(n,size=(10000,(n+3)//4,1))
    sample=values[(i+np.arange(4))%n].reshape(10000,-1)[:,:n]
    return np.quantile(np.nanmean(sample,axis=1),[.025,.975])

def summary(x):
    out=[]
    for side,a in x.groupby('side'):
        for rule in ['base','breakout','momentum']:
            audit=pd.read_csv("coverage.csv")
            gaps=audit.loc[(audit.side==side)&audit.reason.notna(),"day"]
            for block,start,end in [('early','2021-12-01','2023-12-31'),('late','2024-01-01','2026-11-30'),('all','2021-12-01','2026-11-30')]:
                b=a if block=='all' else a[a.block==block]
                t=b[b[rule]]
                z=t.groupby('day')[['net','double']].sum()
                w=z.net
                lo,hi=boot(w,start,end,gaps)
                pos=w[w>0]
                def share(k):
                    return 100*pos.nlargest(k).sum()/pos.sum() if len(pos) else None
                out.append(dict(side=side,rule=rule,block=block,n=len(w),wins=len(pos),net=w.sum(),
                    top1=share(1),top5=share(5),ex5=w.sum()-pos.nlargest(5).sum(),
                    double=z.double.sum(),stress=z.double.sum()-z.double.clip(lower=0).nlargest(5).sum(),
                    ex5legs=w.sum()-t.net.clip(lower=0).nlargest(5).sum(),lo=lo,hi=hi,skew=w.skew()))
    result=pd.DataFrame(out)
    result["robust"]=False
    for key,v in result.groupby(["side","rule"]):
        result.loc[v.index,"robust"]=bool((v.net>0).all() and (v.stress>0).all() and (v.lo>0).all())
    return result

def profile(x):
    out=[]
    for side,a in x.groupby('side'):
        for block,b in [('all',a),*a.groupby('block')]:
            w=b.groupby('day').net.sum()
            for group,idx in [('top',w.nlargest(5).index),('loss',w[w<0].index)]:
                t=b[b.day.isin(idx)]
                row=dict(side=side,block=block,group=group,n=len(idx),alt=t.alt.sum(),eth=t.eth.sum(),paid=t.paid.sum())
                for k in ['volM','amihud','move','oi','fundingBP','btc','nominal']:
                    v=t.groupby('day')[k].median().dropna()
                    row[k]=v.median() if len(v) else None
                    row[k+'N']=len(v)
                row.update(t.drop_duplicates('day').phase.value_counts().to_dict())
                out.append(row)
    return pd.DataFrame(out).fillna({'up':0,'down':0,'flat':0})

def events():
    rows=[]
    for c,a in daily.items():
        first=min(a)
        if c[:-4] in EXCLUDED or c in suspect or first==date(2021,10,1): continue
        for age in cuts:
            d=first+age*DAY
            if d<date(2021,12,1) or d+5*DAY>=END: continue
            ok=all(d-i*DAY in a for i in range(-5,age+1))
            ratio=a[d+5*DAY][0]/a[d][0] if ok else np.nan
            r=dict(coin=c,day=str(d),age=age,block='early' if d.year<2024 else 'late',
                long=100*(ratio-1-.001*(1+ratio)),short=100*(1-ratio-.001*(1+ratio)),
                cost=100*.001*(1+ratio),**features(c,d))
            # Seven full prior days are not available at day 7. Use the same
            # five completed days D-6..D-2 for all event profiles.
            history=[a.get(d-i*DAY) for i in range(2,7)]
            if all(history):
                r.update(volM=np.mean([v for o,k,v in history])/1e6,
                         amihud=np.mean([abs(k/o-1)*1e10/v for o,k,v in history]),
                         move=100*(history[0][1]/history[-1][0]-1))
            rows.append(r)
    return pd.DataFrame(rows)

def panel(x):
    out=[]
    for key in ['block','phase']:
        for (age,group),t in x.groupby(['age',key]):
            for side in ['long','short']:
                y=t[side].dropna()
                out.append(dict(age=age,group=group,side=side,n=len(y),missing=len(t)-len(y),
                    mean=y.mean(),median=y.median(),hit=100*(y>0).mean(),double=(y-t.cost).mean(),
                    trimmed=y.drop(y.nlargest(5).index).mean(),worst=y.min(),best=y.max()))
    return pd.DataFrame(out)

if __name__=='__main__':
    daily,aux,suspect=inputs()
    x=ledger()
    s=summary(x)
    for r in pd.read_csv('results.csv').query("rule=='base'").itertuples():
        y=s[(s.side==r.side)&(s.block==r.block)&(s.rule=='base')].iloc[0]
        for k in ('n','net','double','stress','ex5'):
            assert math.isclose(y[k],getattr(r,k),abs_tol=1e-7)
    e=events()
    e[['coin','day','age']].to_csv('check.csv',index=False)
    assert Path('check.csv').read_bytes()==Path('targets.csv').read_bytes()
    from extras import enrich,profiles
    details=enrich(e,daily)
    for name,v in [('netpanel',panel(details)),('factors',profiles(details)),('summary',s),('profile',profile(x)),('panel',panel(e)),('trades',x),('events',details)]:
        v.to_csv(name+'2329.csv',index=False,float_format='%.6f')
