"""Frozen 120-minute routes. No exit search."""
from pathlib import Path
import numpy as np
import pandas as pd
import sys
sys.path.insert(0,str(Path('../qt561-580').resolve()))
from review import path

def data():
    x=pd.read_csv('../qt601-620/ledger.csv',parse_dates=['start'])
    y=pd.read_csv('../btc251-260/strength.csv',parse_dates=['start'])
    a=x.merge(y,on=['symbol','start','failed'],how='outer',validate='many_to_one')
    if len(a)!=1162 or a.isna().any().any() or a.duplicated(['symbol','start','cost']).any():
        raise ValueError('schedule')
    if not np.allclose(a.vol_x,a.vol_y,rtol=1e-8) or not a.strong.eq(a.residual>0).all():
        raise ValueError('features')
    a['limit']=a.share.where(a.share>0)
    a['maker']=a.base
    a['year']=a.start.dt.year
    return a.sort_values(['start','symbol'])

def select(d,arm):
    if arm=='dot':
        return d[~((d.symbol=='DOT')&d.failed)]
    if arm=='strong':
        return d[d.strong]
    if arm=='base':
        return d
    raise ValueError(arm)

def rms(pairs):
    w=[x for x,n in pairs if n>0]
    return float(np.sqrt(np.mean(np.square(w)))) if w else 0.

def account(a,ref=None):
    h=pd.DataFrame(path(a,2))
    h['year']=h.start.dt.year
    pre=h.f.shift(fill_value=0)
    h['rate']=(h.f-pre)/(.25*np.minimum(1000,1000+pre))
    h['lag']=0.
    for y in range(2024,2027):
        prev=h[h.year==y-1]
        pairs=list(zip(prev.weight,prev.fills))
        w=rms(pairs)
        if ref and abs(ref(pairs)-w)>1e-10:
            raise ValueError('rms')
        h.loc[h.year==y,'lag']=w
    nav=peak=1000.
    result=[]
    for r in h.itertuples():
        nav+=min(nav,1000)*r.lag*r.rate
        peak=max(peak,nav)
        result.append((nav-1000,100*(1-nav/peak)))
    h[['prior_net','prior_dd']]=result
    for y in [0,2023,2024,2025,2026]:
        x=h if not y else h[h.year==y]
        if x.empty:
            continue
        p=h[h.year<y]
        def gain(c):
            return x[c].iloc[-1]-(p[c].iloc[-1] if len(p) else 0)
        yield dict(year=y,filled=int((x.fills>0).sum()),active=int(((x.fills>0)&(x.weight>0)).sum()),
            kelly=gain('k'),fixed25=gain('f'),prior=gain('prior_net'),quote=x.lag.iloc[0] if y else None,
            kdd=h.kdd.max() if not y else None,fdd=h.fdd.max() if not y else None,
            prior_dd=h.prior_dd.max() if not y else None)

def analyze(ref=None):
    d=data()
    single=[]
    portfolios=[]
    diag=[]
    mix=d[d.symbol.isin(['ALGO','DOT'])]
    same=mix[(mix.cost==1)&mix.joint&(mix.share>0)].groupby('start').base.agg(['size','sum'])
    worst=same[same['size']==2]['sum'].idxmin()
    print('Worst shared',worst)
    for k,g in d.groupby('cost'):
        for s,b in g.groupby('symbol'):
            for arm in (['base','dot','strong'] if s=='DOT' else ['base','strong']):
                for y in [0,*sorted(b.year.unique())]:
                    z=b if y==0 else b[b.year==y]
                    x=select(z,arm)
                    daily=x.groupby(x.start.dt.date).base.sum()
                    single.append(dict(cost=k,symbol=s,arm=arm,year=y,n=len(x),fills=x.limit.count(),
                        net=x.base.sum(),delta=x.base.sum()-z.base.sum(),
                        ex3=daily.sum()-daily.clip(lower=0).nlargest(3).sum(),
                        exyear=select(b[b.year!=y],arm).base.sum() if y else None))
        for arm in ('base','dot','strong'):
            x=select(mix[mix.cost==k],arm)
            days=x.groupby(x.start.dt.date).base.sum().nlargest(3)
            for test,v in [('all',x),('no_joint_loss',x[x.start!=worst]),('no_top3',x[~x.start.dt.date.isin(days[days>0].index)])]:
                for r in account(v,ref):
                    portfolios.append(dict(cost=k,arm=arm,test=test,**r))
    for (s,win),g in d[(d.cost==1)&(d.share>0)].groupby(['symbol',d.base>0]):
        diag.append(dict(symbol=s,positive=win,n=len(g),vol=g.vol_y.median(),
            buy=g.buy.median(),residual=g.residual.median(),strong=g.strong.sum()))
    if not ref:
        for name,rows in [('single',single),('accounts',portfolios),('profile',diag)]:
            pd.DataFrame(rows).to_csv(name+'.csv',index=False,float_format='%.10g')

if __name__=='__main__':
    analyze()
