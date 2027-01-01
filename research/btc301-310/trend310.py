"""Frozen diagnostics; inputs strictly before signal UTC."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path('../btc271-280').resolve()))
from frozen280 import series,collect

def features(opens,side):
    p=np.asarray(opens,float)
    if side not in (-1,1) or p.shape!=(21,) or not np.isfinite(p).all() or p.min()<=0:
        raise ValueError('input')
    x=np.diff(np.log(p))
    sigma=x.std(ddof=1)
    if sigma<=1e-14:
        raise ValueError('flat')
    return sigma,side*x.sum()/(sigma*np.sqrt(20)),side*(x[10:].sum()-x[:10].sum())

def run(ref=None):
    months=[f'{y}-{m:02}' for y in range(2021,2027) for m in range(1,13) if (y,m)!=(2026,12)]
    files=collect(f'monthly/klines/BTCUSDT/1d/BTCUSDT-1d-{m}.zip' for m in months)
    o=series(files,'BTC','1d',months).o
    a=pd.read_csv('../btc291-300/phase.csv',parse_dates=['start','day'])
    b=pd.concat(pd.read_csv('../'+p,parse_dates=['start']) for p in ['btc271-280/signals.csv','btc281-290/short.csv'])
    d=a.merge(b[['symbol','side','start','opening']],on=['symbol','side','start'],validate='one_to_one')
    if len(d)!=126:
        raise ValueError('calendar')
    rows=[]
    for r in d.itertuples():
        t=r.start-pd.Timedelta('1min')
        j=o.index.searchsorted(t)
        x=o.iloc[j-21:j]
        if x.index[-1]!=r.day or abs(x.iloc[-1]/x.iloc[0]-1-r.btc20)>1e-11:
            raise ValueError('day')
        z=features(x,r.side)
        if ref and not np.allclose(z,ref(x.tolist(),r.side),atol=1e-10,rtol=0):
            raise ValueError('reference')
        sigma,score,acc=z
        rows.append(dict(start=r.start,symbol=r.symbol,opening=r.opening,sigma=sigma,score=score,
            phase='range' if abs(score)<1 else 'trend' if score>0 else 'opposed',
            acceleration=acc,accelerating=acc>0))
    out=pd.DataFrame(rows)
    out.to_csv('trend.csv',index=False,float_format='%.15g')
    print(out.groupby(['symbol','phase']).accelerating.agg(['size','sum']))

if __name__=='__main__':
    run()
