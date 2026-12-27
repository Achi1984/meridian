"""Fixed protocol #3010. Entry-year breakdown and exit-week stress."""
from pathlib import Path
import numpy as np
import pandas as pd
import sys
import risk51
from paths23 import MODELS,HORIZONS


def split(x,y):
    return ((len(x)-len(y))*(np.mean(x)+np.mean(y))/2,
            (np.mean(x)-np.mean(y))*(len(x)+len(y))/2)


def stress(x):
    return sum(x)-sum(sorted(v for v in x if v>0)[-5:])


def block(delta):
    n=len(delta)
    base=np.random.default_rng(2301).integers(n,size=(10000,(n+3)//4))
    ids=((base[:,:,None]+np.arange(4))%n).reshape(10000,-1)[:,:n]
    return np.percentile(np.asarray(delta)[ids].mean(axis=1),[.5,99.5])


def summary(g):
    return dict(n=len(g),wins=int((g.base>0).sum()),hit_pct=100*(g.base>0).mean(),
        gross=g.gross.sum(),fees=g.fee.sum(),funding=g.funding.sum(),net=g.base.sum(),
        mean=g.base.mean(),median=g.base.median(),ex5=stress(g.base))


def allocation(g,model):
    # Mark open positions with a liquidation reserve and keep proceeds in cash.
    history=g[['step'+str(i) for i in range(96)]].to_numpy().copy()
    if model in ('exit4','exit12'):
        k=15 if model=='exit4' else 47
        history[:,k:]=history[:,k:k+1]
    if model in ('partial','scaled_partial'):
        cut=history[:,15]>0
        history[cut,16:]=.5*(history[cut,16:]+history[cut,16:17])
    if model.startswith('scaled'):
        history*=g.w.to_numpy()[:,None]
    np.testing.assert_allclose(history[:,-1],g[model],atol=1e-8,rtol=0)
    prior=np.r_[0.,np.cumsum(history[:-1,-1])]
    if min(prior)+1000<100:
        raise ValueError('budget')
    start=-2*g.bp.to_numpy()/100
    if model.startswith('scaled'):
        start*=g.w.to_numpy()
    values=np.r_[1000.,1000+(np.column_stack([start,history])+prior[:,None]).flatten()]
    return 100*max(1-values/np.maximum.accumulate(values))


def calendar(g,model,grid):
    # Fixed exits and first partial exits occur on the entry date (00:15 UTC entry).
    first=pd.to_datetime(g.entry,unit='ms').dt.to_period('W-SUN')
    last=pd.to_datetime(g.exit,unit='ms').dt.to_period('W-SUN')
    sale=g[model]*0
    if model in ('exit4','exit12'):
        sale=g[model]
    if model in ('partial','scaled_partial'):
        sale=.5*g.m255.where(g.m240>0,0.)
        if model=='scaled_partial':
            sale*=g.w
    def sums(x,by):
        return x.groupby(by).sum().reindex(grid,fill_value=0.)
    return sums(sale,first)+sums(g[model]-sale,last)


def run(out,reference=None):
    df=pd.read_csv(out/'paths.csv')
    df['date']=pd.to_datetime(df.entry,unit='ms')
    annual,parts,effects,curve,variants,exits=[],[],[],[],[],[]
    for (m,bp),g in df.groupby(['market','bp'],sort=False):
        key=dict(market=m,bp=bp)
        for year,h in g.groupby(g.date.dt.year):
            annual.append(dict(**key,year=year,scope='all',**summary(h)))
            for field in ('phase','symbol'):
                for label,f in h.groupby(field):
                    parts.append(dict(**key,year=year,field=field,label=label,**summary(f)))
        if m!='early':
            for scope,v in [('all',g),('common',g[g.date.dt.strftime('%m%d').between('0129','1130')])]:
                a=v[v.date.dt.year==2024]
                for year in (2025,2026):
                    b=v[v.date.dt.year==year]
                    freq,quality=split(a.base,b.base)
                    if reference:
                        np.testing.assert_allclose([freq,quality],reference(a.base.tolist(),b.base.tolist()),atol=1e-8,rtol=0)
                    if abs(freq+quality-a.base.sum()+b.base.sum())>1e-7:
                        raise ValueError('attribution')
                    effects.append(dict(**key,scope=scope,other_year=year,n24=len(a),n_other=len(b),
                        net24=a.base.sum(),net_other=b.base.sum(),frequency=freq,per_signal=quality))
                if scope=='common':
                    for year,h in v.groupby(v.date.dt.year):
                        annual.append(dict(**key,year=year,scope=scope,**summary(h)))
        for y,h in [('all',g),*list(g.groupby(g.date.dt.year))]:
            for model in MODELS:
                delta=h[model]-h.base
                exits.append(dict(**key,period=y,model=model,n=len(h),net=h[model].sum(),
                    better=(delta>1e-8).sum(),worse=(delta< -1e-8).sum(),delta=delta.sum(),
                    saved=delta[delta>0].sum(),foregone=-delta[delta<0].sum(),ex5=stress(h[model])))
            for i in HORIZONS:
                x=h['m'+str(i*15)]
                curve.append(dict(**key,period=y,minutes=15*i,n=len(x),net=x.sum(),mean=x.mean(),
                    median=x.median(),hit_pct=100*(x>0).mean(),
                    gave_back=((x>0)&(h.base<=0)).sum(),recovered=((x<=0)&(h.base>0)).sum(),
                    median_peak=h.high.median(),median_trough=h.low.median()))
        start,end=risk51.WINDOWS['early' if m=='early' else 'OKX']
        grid=pd.period_range(pd.Timestamp(start,unit='ms'),pd.Timestamp(end-1,unit='ms'),freq='W-SUN')
        weeks=pd.to_datetime(g.exit,unit='ms').dt.to_period('W-SUN')
        for model in MODELS:
            x=g[model]
            weekly=x.groupby(weeks).sum().reindex(grid,fill_value=0.)
            diff=(x-g.base).groupby(weeks).sum().reindex(grid,fill_value=0.)
            actual=calendar(g,model,grid)
            if abs(actual.sum()-x.sum())>1e-7:
                raise ValueError('weekly')
            lo,hi=block(diff)
            variants.append(dict(**key,model=model,n=len(g),net=x.sum(),delta=x.sum()-g.base.sum(),
                mean_size=100*g.w.mean() if model.startswith('scaled') else 100.,
                dd15=allocation(g,model),ex5=stress(x),ex5_weeks=stress(weekly),ex5_actual=stress(actual),low=lo,high=hi,
                passed=lo>0 and min(x.sum(),stress(x),stress(weekly),stress(actual))>0))
    for label,rows in [('annual',annual),('parts',parts),('effects',effects),('curve',curve),('variants',variants),('exits',exits)]:
        pd.DataFrame(rows).to_csv(out/(label+'.csv'),index=False,float_format='%.8f')


if __name__=='__main__':
    run(Path(sys.argv[1]))
