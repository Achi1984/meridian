"""Offline age landmarks, USD-M 1d opens. No portfolio or trading integration."""
import json, math, sys
from pathlib import Path
import pandas as pd
import numpy as np
from universe import load,D,END
from concentration import analyze
from check1485.reference import net

def settle(rates,start):
    events=[v for v in rates if 0<=v[0]<=120]
    if not events or events[0][0]!=0 or events[-1][0]!=120:
        return None
    paid=0
    for (prev,*_), (h,interval,r,mark) in zip(events,events[1:]):
        if not mark or mark<=0 or h-prev!=interval or interval not in (1,2,4,8):
            return None
        paid+=100*r*mark/start
    return paid

def signals(a,d):
    last,*old=[a[d-i*D][0] for i in range(1,22)]
    return int(np.sign(last-old[-1])),int(last>max(old))-int(last<min(old))

def extract(root,archive):
    aux={}
    for folder,prefix in [(root,'extra'),(archive,'late')]:
        for i in range(8):
            with (folder/f'{prefix}{i}.jsonl').open() as f:
                for c,t,*values in map(json.loads,f):
                    if (c,t) in aux or t>='2026-11-26':
                        raise ValueError((c,t))
                    aux[c,t]=values
    rows=[]
    for c,d,age,a,b in load(root):
        r=dict(coin=c,day=str(d),age=age,last=str(max(a)),status='price_gap')
        rows.append(r)
        if not all(d+i*D in a for i in range(-age,6)):
            continue
        oi0,oi1,depth,rates=aux[c,str(d)]
        entry=a[d][0]
        paid=settle(rates,entry)
        if paid is None:
            r.update(status='funding_gap')
            continue
        prior=[v for h,_,v,_ in rates if -24<=h<0]
        btc=b[d-D][0]/b[d-31*D][0]-1
        mom,br=signals(a,d) if age>=30 else (None,None)
        r.update(status='ok',entry=entry,exit=a[d+5*D][0],paid=paid,
                 momentum=mom,breakout=br,depth=depth,
                 volume=np.mean([a[d-i*D][2] for i in range(2,7)]),
                 phase='up' if btc>.05 else 'down' if btc<-.05 else 'flat',
                 oi=oi1/oi0-1 if oi0 and oi1 else None,
                 funding=prior[-1] if prior else None)
    return pd.DataFrame(rows)

def calculate(x):
    if (x.day>='2026-11-26').any() or (x['last']>=str(END)).any() or x.duplicated(['coin','day']).any():
        raise ValueError('cutoff or duplicate')
    y=x.loc[x.status=='ok'].copy()
    ratio=y.exit/y.entry
    for side,s in [('long',1),('short',-1)]:
        for cost,suffix in [(7,''),(14,'2')]:
            k=side+suffix
            y[k]=s*(100*(ratio-1)-y.paid)-cost*.01*(1+ratio)
            expected=[net(r.entry,r.exit,r.paid,cost,side) for r in y.itertuples()]
            np.testing.assert_allclose(y[k],expected,atol=1e-10,rtol=0)
    y['group']=np.select([y.oi.isna()|y.funding.isna(),(y.funding>0)&(y.oi<=0),
                          y.funding>0,y.oi<=0],
                         ['missing','F+ OI<=0','F+ OI+','F<=0 OI<=0'],'F<=0 OI+')
    return y

def report(x):
    y=calculate(x)
    def save(z,name):
        z.to_csv(name+'.csv',index=False,float_format='%.6f')
    save(pd.crosstab(x.age,x.status).reset_index(),'coverage')
    save(x.groupby('coin').agg(last=('last','first'),targets=('age','size'),
        complete=('status',lambda s:(s=='ok').sum())).reset_index(),'contracts')
    for key in ['age','group','phase']:
        rows=[]
        for label,z in y.groupby('age' if key=='age' else ['age',key]):
            for side in ['short','long']:
                a=z[side]
                rows.append(dict(age=z.age.iloc[0],segment='all' if key=='age' else label[1],
                    side=side,n=len(z),mean=a.mean(),median=a.median(),hit=(a>0).mean(),
                    double=z[side+'2'].mean(),volume=z.volume.median(),depth=z.depth.median(),
                    depth_n=z.depth.count(),worst=a.min(),best=a.max()))
        save(pd.DataFrame(rows),key)
    summary,ci=analyze(y)
    z=y[y.age>=30].copy()
    for key in ['momentum','breakout']:
        z[key]=np.select([z[key]>0,z[key]<0],[z.long,z.short],0.)
    save(z.groupby(z.day.str[:4].rename('year'))[['short','long','momentum','breakout']].sum().reset_index(),'years')
    save(summary,'summary')
    save(ci,'comparisons')
    print(len(x),len(y),y.coin.nunique(),y[y['last']<'2026-11-30'].coin.nunique())
    print(summary.to_string(index=False))

if __name__=='__main__':
    if len(sys.argv)==3:
        data=extract(Path(sys.argv[1]),Path(sys.argv[2]))
        for i in range(0,len(data),350):
            data.iloc[i:i+350].to_csv(f'panel{i:04}.csv',index=False)
    report(pd.concat([pd.read_csv(p,float_precision='round_trip') for p in sorted(Path('.').glob('panel????.csv'))],ignore_index=True))
