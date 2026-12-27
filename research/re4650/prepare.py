from sources import get,COINS,MONTHS
import pandas as pd
import numpy as np
import io
from pathlib import Path

ERAS={'early':('2022-01-29','2024-01-01'),'late':('2024-01-29','2026-12-01')}
STEP=900000
def load(kind,c,manifest):
    parts=[]
    for m in MONTHS:
        raw,h=get(kind,c,m)
        manifest.append((kind,c,m,h))
        import zipfile
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            with z.open(z.namelist()[0]) as f:
                skip=int(not f.read(1).isdigit())
        df=pd.read_csv(io.BytesIO(raw),compression='zip',skiprows=skip,header=None,
                       usecols=[0,1,2] if kind=='fund' else [0,1,2,4,7])
        df.columns=['t','interval','rate'] if kind=='fund' else ['t','open','high','close','volume']
        ts=df.pop('t')
        if kind=='spot' and m>='2025-01':
            ts=ts//1000
        df.index=pd.to_datetime(ts,unit='ms')
        if not (df.index.strftime('%Y-%m')==m).all() or not np.isfinite(df.values).all():
            raise ValueError((kind,c,m))
        parts.append(df)
    a=pd.concat(parts)
    assert a.index.is_unique and a.index.is_monotonic_increasing
    grid=pd.date_range('2022-01-01','2026-12-01',freq='15min',inclusive='left')
    if kind=='fund':
        stamps=a.index.floor('min')
        assert stamps[0]==grid[0] and stamps[-1]==grid[::32][-1]
        assert stamps.isin(grid).all() and a.interval.isin([2,4,8]).all()
        delta=stamps.to_series().diff().dt.total_seconds().values[1:]/3600
        exceptions=stamps[1:][delta!=a.interval.values[1:]]
        assert list(exceptions)==([pd.Timestamp('2022-11-10 04:00')] if c=='SOL' else [])
        assert grid[::32].isin(stamps).all()
        assert len(a)==(5460 if c=='SOL' else 5385)
    else:
        assert (a.open>0).all() and (a.close>0).all()
        assert a.index.isin(grid).all()
        a=a.reindex(grid)
    return a


def classify(w,v):
    ticks=np.rint(np.array(w)*1e8).astype(np.int64)
    assert ticks.argmin()<ticks.argmax() and ticks.max()*100>ticks.min()*103
    return (2*ticks[-1]<=ticks.max()+ticks.min(),v[-1]>np.mean(v[:-1]),
            int(ticks[-1])*int(ticks[-3])>int(ticks[-2])**2)


def long_analysis():
    report=[]
    manifest=[]
    original=pd.read_csv('../re4145/manifest.csv').set_index('archive').sha256
    for coin in COINS:
        prices=load('spot',coin,manifest)
        for era,(start,end) in ERAS.items():
            df=prices.loc[(prices.index>=start)&(prices.index<end)]
            o,c,v=[df[k].values for k in ['open','close','volume']]
            cash=1000/6
            free=0
            windows=np.lib.stride_tricks.sliding_window_view(c,5)
            t=np.rint(windows*1e8)
            mask=(t.argmax(1)>t.argmin(1))&(100*t.max(1)>103*t.min(1))
            for k in np.flatnonzero(mask):
                i=k+5
                if i<free or i+5>=len(o) or not np.isfinite(o[k:i+6]).all():
                    continue
                failed,loud,accel=classify(c[k:i],v[k:i])
                a,b,d=o[i+1],o[i+3],o[i+5]
                q=cash/(a*1.0007)
                p=q*d*.9993-cash
                report.append([coin,era,df.index[i],failed,loud,accel,10000*(a/c[i-1]-1),
                               q*(b-a),q*(d-b),q*(d-a),q*(d+a)*.0007,p,p<0,d<a,d>=a and p<0])
                cash+=p
                free=i+5
    for _,coin,m,h in manifest:
        assert original[f'{coin}USDT-15m-{m}.zip']==h
    rows=pd.DataFrame(report,columns='coin era signal failed loud accel wait_bp first second gross cost net loss price_loss flipped'.split())
    assert rows.groupby('era').size().tolist()==[1393,1742]
    control=pd.read_csv('../re4145/scores.csv').query("rule=='ordered' and bp==7 and delay==15 and coin!='Mix'")
    for r in control.itertuples():
        x=rows[(rows.era==r.era)&(rows.coin==r.coin)]
        assert len(x)==r.n and abs(x.net.sum()-r.net)<1e-5
    rows.to_csv('events.csv',index=False)
    for name,cols in [('losses',['era']),('failure',['era','failed']),('activity',['era','loud','accel'])]:
        groups=rows.groupby(cols)
        out=groups[['loss','price_loss','flipped','first','second','gross','cost','net']].sum()
        out['count']=groups.size()
        out['mean_wait_bp']=groups.wait_bp.mean()
        out['mean_net']=groups.net.mean()
        out.to_csv(name+'.csv',float_format='%.6f')


if __name__=='__main__':
    long_analysis()
    for coin in COINS:
        for kind in ['fund','perp']:
            a=load(kind,coin,[])
            print(coin,kind,len(a),a.isna().any(axis=1).sum(),flush=True)
