from audit600 import pd,limit
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path('../qt561-580').resolve()))
from review import path

def build():
    a=pd.read_csv('../qt541-560/full.csv',parse_dates=['start'])
    b=pd.read_csv('../btc231-240/events.csv',parse_dates=['start'])
    d=a.merge(b,on=['symbol','start','warm'],validate='many_to_one',how='outer')
    if len(d)!=1534 or d.isna().any().any() or d.duplicated(['symbol','start','cost']).any():
        raise ValueError('calendar')
    fast=d.vol>=5
    entry=np.where(fast,d.opening,[limit(r.symbol,r.opening) for r in d.itertuples()])
    d['share']=np.where(fast,1.,d.part)
    d['limit']=np.where(d.share>0,1.,np.nan)
    def value(price,funding):
        return 1000*d.share*((price-funding)/entry-1-d.cost*(np.where(fast,7,2)+7*price/entry)/10000)
    if not np.allclose(value(d.end,d.full_paid),d.adaptive,atol=1e-6,rtol=0):
        raise ValueError('reconstruction')
    d['shock']=np.where(d.minutes==120,d.adaptive,value(d.early,d.paid))
    d['delta']=d.shock-d.adaptive
    return d

def account(d,n):
    h=pd.DataFrame(path(d,n))
    live=h.fills>0
    rms=np.sqrt(h.loc[live,'weight'].pow(2).mean())
    # Recover group returns before sizing from the independent 25% path.
    pre=h.f.shift(fill_value=0)
    ret=(h.f-pre)/(.25*np.minimum(1000,1000+pre))
    nav=peak=1000.
    dd=0.
    for r in ret:
        nav+=rms*min(1000,nav)*r
        peak=max(nav,peak)
        dd=max(dd,1-nav/peak)
    return dict(groups=int(live.sum()),active=int((live&(h.weight>0)).sum()),
        kelly=h.k.iloc[-1],dd=h.kdd.max(),rms=rms,fixed=nav-1000,fixed_dd=dd*100,quarter=h.f.iloc[-1])

def run():
    d=build()
    moves=d[(d.minutes<120)&(d.share>0)]
    moves[['symbol','start','cost','warm','minutes','share','adaptive','shock','delta']].to_csv('changes.csv',index=False,float_format='%.12g')
    out=[]
    for (s,k,w),g in moves.groupby(['symbol','cost','warm']):
        for y in [0,*sorted(g.start.dt.year.unique())]:
            x=g if not y else g[g.start.dt.year==y]
            out.append(dict(symbol=s,cost=k,warm=w,year=y,n=len(x),improved=(x.delta>0).sum(),
                avoided=x.delta.clip(lower=0).sum(),given_up=x.delta.clip(upper=0).sum(),
                net=x.delta.sum(),ex_best=x.delta.sum()-max(0,x.delta.max())))
    pd.DataFrame(out).to_csv('effects.csv',index=False,float_format='%.10g')
    risk=[]
    for k,g in d[d.warm].groupby('cost'):
        for market in ('ALGO','DOT','mix'):
            a=g if market=='mix' else g[g.symbol==market]
            for arm in ('adaptive','shock'):
                risk.append(dict(symbol=market,cost=k,arm=arm,**account(a.assign(maker=a[arm]),2 if market=='mix' else 1)))
    pd.DataFrame(risk).to_csv('risk.csv',index=False,float_format='%.10g')

if __name__=='__main__':
    run()
