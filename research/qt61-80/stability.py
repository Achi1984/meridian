"""Fixed protocol #3488. Statistical diagnostics only."""
from hashlib import sha256
from pathlib import Path
import numpy as np
import pandas as pd
from kelly import fraction

SEED=20270101
ID='strategy_id'


def blocks(n,count):
    if n<1 or count<1:
        raise ValueError('empty sample')
    rng=np.random.Generator(np.random.PCG64(SEED))
    starts=rng.integers(n,size=(count,(n+2)//3))
    return ((starts[:,:,None]+np.arange(3))%n).reshape(count,-1)[:,:n]


def quarters(samples):
    x=np.asarray(samples,dtype=float)
    if x.ndim!=2 or min(x.shape)<1 or not np.isfinite(x).all() or x.min()<=-1:
        raise ValueError('invalid observations')
    pos=x.sum(axis=1)>0
    full=(x/(1+x)).sum(axis=1)>=0
    z=np.where(pos & full, .25, 0.)
    mask=pos & ~full
    r=x[mask]
    if len(r):
        low,high=np.zeros(len(r)),np.ones(len(r))
        for _ in range(48):
            mid=(low+high)/2
            inc=(r/(1+r*mid[:,None])).sum(axis=1)>0
            low=np.where(inc,mid,low)
            high=np.where(inc,high,mid)
        z[mask]=(low+high)/8
    return z


def path_metrics(x):
    x=np.asarray(x,float)
    if x.ndim!=2 or not x.size or not np.isfinite(x).all() or x.min()<=-1:
        raise ValueError('invalid paths')
    nav=np.cumprod(1+x,axis=1)
    peak=np.maximum(1.,np.maximum.accumulate(nav,axis=1))
    if not np.isfinite(nav).all() or nav.min()<=0:
        raise ValueError('nonfinite path')
    return nav[:,-1],(1-nav/peak).max(axis=1)


def simulate(matrix,labels):
    x=np.asarray(matrix,float)
    if x.ndim!=2 or x.shape[1]!=len(labels):
        raise ValueError('unpaired paths')
    if len(x)<3:
        return []
    draw=blocks(len(x),10000)
    result=[]
    for j,label in enumerate(labels):
        end,dd=path_metrics(x[draw,j])
        q=np.percentile(end-1,[5,50,95])*100
        result.append(dict(method=label,periods=len(x),loss_pct=100*np.mean(end<1),
            p05_pct=q[0],median_pct=q[1],p95_pct=q[2],dd95_pct=100*np.percentile(dd,95),
            dd5_hit_pct=100*np.mean(dd>=.05-1e-14),dd10_hit_pct=100*np.mean(dd>=.1-1e-14)))
    return result


def read(name,pin):
    p=Path('../qt41-60')/name
    if sha256(p.read_bytes()).hexdigest()!=pin:
        raise ValueError('modified '+name)
    return pd.read_csv(p)


def analyze():
    d=read('kelly.csv','a5ad2f2ef29cfde9d56d55d8bb3513934f1d8f166cae7530b70120048db13920')
    d=d[d.kind=='Konto'].set_index(ID,verify_integrity=True).copy()
    p=read('walk.csv','91dee9efc0d185101c1b0b9207f16399b4f5f458f4d41e787e573385d885af0a')
    out=[]
    for key,g in p.groupby(ID):
        x=g.sort_values(['exit','entry'],kind='stable').net.to_numpy()/1000
        if key not in d.index or len(x)!=d.at[key,'closed'] or abs(fraction(x)/4-d.at[key,'quarter'])>1e-8:
            raise ValueError('ledger '+key)
        if len(x)>1:
            loo=quarters(np.stack([np.delete(x,j) for j in range(len(x))]))
            d.loc[key,['omit_min','omit_max']]=[loo.min(),loo.max()]
        if len(x)>=3:
            q=quarters(x[blocks(len(x),2000)])
            d.loc[key,['zero_pct','ceiling_pct','q05','q50','q95']]=[
                100*np.mean(q==0),100*np.mean(q==.25),*np.percentile(q,[5,50,95])]
        h=g.dropna(subset=['quarter']).sort_values(['exit','entry'],kind='stable')
        if h.empty:
            continue
        if (h.prior<30).any() or not h.quarter.between(0,.25).all():
            raise ValueError('invalid forward size')
        avg=h.quarter.mean()
        paths=np.column_stack([h.scaled,h.net*.25,h.net*avg])
        d.loc[key,['avg_factor','equal_size_net','timing_net']]=[
            avg,paths[:,2].sum(),(paths[:,0]-paths[:,2]).sum()]
        if abs(paths[:,0].sum()-d.at[key,'scaled_same_trades'])>1e-6:
            raise ValueError('net mismatch')
        for r in simulate(paths/1000,['quarter_kelly','fixed_25','equal_mean']):
            out.append(dict(strategy_id=key,**r))
    if len(d)!=155 or p[ID].nunique()!=85 or len(p)!=1262:
        raise ValueError('inventory')
    return d.reset_index(),pd.DataFrame(out)


if __name__=='__main__':
    for frame,name in zip(analyze(),['accounts','account_stress']):
        frame.to_csv(name+'.csv',index=False,float_format='%.10g')
