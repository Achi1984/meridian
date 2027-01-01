"""BTC-adjusted 15 minute strength, fixed 24h beta estimated before the window."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'btc131-140'))
from events140 import archive,settle
from fetch import COINS


def residual(x,y,b,a):
    x,y=np.asarray(x,float),np.asarray(y,float)
    if x.shape!=y.shape or x.ndim!=1 or len(x)<2 or not np.isfinite(np.r_[x,y,b,a]).all():
        raise ValueError('invalid series')
    z=x-x.mean()
    if x.max()==x.min():
        raise ValueError('no variation')
    beta=z.dot(y-y.mean())/z.dot(z)
    return beta,a-beta*b


def rank(px,t,ref=None):
    prev=px.loc[t-pd.Timedelta(hours=24):t]
    if len(prev)!=289 or not np.isfinite(prev.values).all():
        raise ValueError('history')
    r=prev.pct_change(fill_method=None).iloc[1:]
    now=px.loc[t+pd.Timedelta(minutes=15)]/px.loc[t]-1
    out=[]
    for c in COINS[1:]:
        args=(r.BTC.tolist(),r[c].tolist(),now.BTC,now[c])
        beta,alpha=residual(*args)
        if ref and not np.allclose([beta,alpha],ref(*args),rtol=0,atol=1e-10):
            raise ValueError('beta')
        out.append(dict(coin=c,raw=now[c],beta=beta,residual=alpha))
    return pd.DataFrame(out).set_index('coin')


def build(ref=None):
    a=pd.read_csv(ROOT/'btc131-140/events.csv',parse_dates=['time'])
    rows=[]
    for year in (2025,2026):
        group=a[(a.time.dt.year==year)&(a.side!=0)]
        p={c:archive(year,c,'klines') for c in COINS}
        px=pd.DataFrame({c:v.open for c,v in p.items()})
        dec=pd.DataFrame({c:archive(year-1,c,'klines').open.loc[str(year-1)+'-12-31'] for c in COINS})
        px=pd.concat([dec,px.loc[str(year)]])
        m={c:archive(year,c,'markPriceKlines') for c in COINS[1:]}
        for t in group.time:
            scores=rank(px,t,ref)
            for mode in ('raw','residual'):
                order=scores.sort_values([mode,'coin']).index
                for c,s in [(c,-1) for c in order[:2]]+[(c,1) for c in order[-2:]]:
                    r=settle(p[c],m[c],t,s,11)
                    stress=settle(p[c],m[c],t,s,22)
                    rows.append(dict(time=t,mode=mode,coin=c,side=s,beta=scores.at[c,'beta'],
                                     score=scores.at[c,mode],r11=r,r22=stress))
    d=pd.DataFrame(rows)
    print(len(d),'legs',len(d)//8*6,'betas')
    if not ref:
        d.to_csv('legs.csv',index=False,float_format='%.12g')

if __name__=='__main__':
    build()
