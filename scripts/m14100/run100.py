"""Exploratory offline comparison #2462. Run from scripts/m14100."""
import csv,json,sys
from pathlib import Path
from types import SimpleNamespace
import pandas as pd
import numpy as np
sys.path.insert(0,'../m1495')
from run95 import prepare,account,START
from check14100.reference import veto

def warnings(change,volume,average,oi,funding):
    if not np.isfinite([change,volume,average,oi,funding]).all():
        return 'missing'
    return 'block' if sum(map(int,[change>0,volume>average,oi>0,funding<0]))>=3 else 'pass'

def liquid(r):
    return r.volume>=1e7 and r.depth>=25000

def classify(rows,root):
    history={}
    for i in range(8):
        with (root/f'days{i}.csv').open() as f:
            for c,d,o,cl,v,*_ in csv.reader(f):
                if d=='missing':
                    continue
                if d>='2026-12-01':
                    raise ValueError(d)
                history[c,d]=float(o),float(v)
    out=[]
    for r,b,*_ in rows:
        day=pd.Timestamp(r.day)
        a=[history[r.coin,str((day-pd.Timedelta(days=i)).date())] for i in range(1,8)]
        args=(a[0][0]/a[1][0]-1,a[1][1],sum(v for _,v in a[2:])/5,r.oi,r.funding)
        status=warnings(*args)
        if veto(*args)!={'block':True,'pass':False,'missing':None}[status]:
            raise ValueError(r.coin)
        out.append(dict(coin=r.coin,day=r.day,flag=status,liquid=liquid(r),
                        squeeze=b[:24,1].max()>=r.entry*1.10,
                        change=args[0],volume=args[1],average=args[2],oi=r.oi,funding=r.funding,
                        depth=r.depth,turnover=r.volume))
    return pd.DataFrame(out)

def evaluate(name,rows,stats):
    for omit in (False,True):
        for bp,slip in [(7,0),(14,0),(14,50)]:
            z,m=account(rows,'vol' if name=='variable' else 'fixed',bp,slip,omit)
            stats.append(dict(m,rule=name))
            if not omit and bp==7 and not name.startswith('common'):
                z.to_csv(name+'.csv',index=False,float_format='%.8f')

def primary(root,late,hour):
    rows=[v for v in prepare(root,late,hour) if v[0].age==30]
    a=classify(rows,root)
    stats=[]
    evaluate('fixed',rows,stats)
    evaluate('variable',rows,stats)
    for name,keep in [('guard',a.flag=='pass'),('liquid',a.liquid)]:
        evaluate(name,[v for v,ok in zip(rows,keep) if ok],stats)
    x=pd.read_csv('fixed.csv')
    y=pd.read_csv('variable.csv')
    pd.testing.assert_frame_equal(x[['coin','day','hour']],y[['coin','day','hour']])
    prev=pd.read_csv('../m1495/D30.csv')
    pd.testing.assert_frame_equal(prev[['coin','day','hour']],y[['coin','day','hour']])
    np.testing.assert_allclose(prev.net,y.net,rtol=0,atol=.000001)
    a=a.merge(x[['coin','day','net']],how='left',validate='one_to_one')
    a.to_csv('flags.csv',index=False,float_format='%.8f')
    print(a.groupby('flag').squeeze.agg(['size','sum']))
    changes=[]
    for name in ['guard','liquid']:
        j=pd.read_csv(name+'.csv')
        pairs=x.merge(j,on=['coin','day'],how='outer',indicator=True)
        for tag,col in [('left_only','net_x'),('right_only','net_y')]:
            w=pairs.loc[pairs._merge==tag,col]
            changes.append(dict(rule=name,kind='removed' if tag=='left_only' else 'added',
                                n=len(w),winners=(w>0).sum(),profits=w[w>0].sum(),losses=w[w<0].sum(),net=w.sum()))
    pd.DataFrame(changes).to_csv('changes.csv',index=False,float_format='%.6f')
    return rows,a,stats

def sample(c,d,k,entry,exit,volume,b,rates):
    if len(b)!=120 or not all(b):
        return None
    bars=np.array(b)
    if bars.shape!=(120,4) or not np.isfinite(bars).all() or bars.min()<=0 or bars[0,0]!=entry or (bars.max(axis=1)!=bars[:,1]).any() or (bars.min(axis=1)!=bars[:,2]).any():
        return None
    if not rates or rates[0][0]!=0 or rates[-1][0]!=120:
        return None
    f=np.zeros(121)
    for (prev,*_), (h,interval,rate,mark) in zip(rates,rates[1:]):
        if not mark or mark<=0 or interval not in (1,2,4,8) or h-prev!=interval:
            return None
        f[h]=rate*mark/entry
    r=SimpleNamespace(coin=c,day=d,age=k,entry=entry,exit=exit,volume=volume)
    return r,bars,f.cumsum(),0.,(pd.Timestamp(d)-START).days*24

def read_archive(folder):
    with open('jobs.csv') as f:
        keys=set((c,d,int(k)) for c,d,k in csv.reader(f))
    out={}
    for i in range(8):
        with (folder/f'days{i}.jsonl').open() as f:
            for c,d,k,*v in map(json.loads,f):
                key=c,d,int(k)
                if key not in keys or key in out or d>='2026-11-26':
                    raise ValueError(key)
                out[key]=v
    if set(out)!=keys:
        raise ValueError('incomplete')
    return out

def minute(r,m):
    if not m or m[0]!=pd.Timestamp(r.day,tz='UTC').value//1000000 or m[1]!=r.entry or min(m[2:])<=0:
        return np.nan
    return (1-m[3]/m[2]/r.entry)*10000

def main(root,late,hour,folder):
    rows,a,stats=primary(root,late,hour)
    raw=read_archive(folder)
    a['short_cost_bp']=[minute(r,raw[r.coin,r.day,30][0]) for r,*_ in rows]
    a[['coin','day','liquid','short_cost_bp']].to_csv('execution.csv',index=False,float_format='%.6f')
    print(a.groupby('liquid').short_cost_bp.agg(['size','count','median','mean',lambda x:x.quantile(.95)]))
    from jobs import targets
    groups={21:[],28:[],30:rows,35:[],42:[]}
    for c,d,k,entry,exit,vol in targets(root):
        if k!=30:
            v=sample(c,d,k,entry,exit,vol,*raw[c,d,k])
            if v:
                groups[k].append(v)
    common=set.intersection(*[{r.coin for r,*_ in group} for group in groups.values()])
    coverage=[]
    for k,group in groups.items():
        group.sort(key=lambda v:(v[0].day,-v[0].volume,v[0].coin))
        coverage.append(dict(age=k,planned=sum(age==k for _,_,age in raw),complete=len(group),common=len(common)))
        if k!=30:
            evaluate('age'+str(k),group,stats)
        evaluate('common'+str(k),[v for v in group if v[0].coin in common],stats)
    pd.DataFrame(coverage).to_csv('coverage.csv',index=False)
    t=pd.DataFrame(stats)
    t.to_csv('results.csv',index=False,float_format='%.6f')
    s=t[(~t.omit)&(t.bps==7)].set_index('rule')[['n','net','dd','ex5weeks']]
    for col,omit,bp,slip,key in [('double',False,14,0,'net'),('ex2025',True,7,0,'net'),('stress',True,14,0,'ex5weeks'),('severe',True,14,50,'ex5weeks')]:
        s[col]=t[(t.omit==omit)&(t.bps==bp)&(t.slip==slip)].set_index('rule')[key]
    print(s.round(2).to_string())
    s.to_csv('summary.csv',float_format='%.6f')

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
