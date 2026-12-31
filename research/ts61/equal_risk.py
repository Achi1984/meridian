"""TS65–67. Compare fixed historical sleeves at 5% ex-post volatility.
Daily constant weights, uninvested cash earns zero. Extra overlay trades have no
additional fees. Not a forecast, signal or executable investment simulation.
"""
from pathlib import Path
import gzip, hashlib, io
from itertools import product
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parent
DIGEST='3cc00f4d7f91889ce8a65261dc6027529b580a7f006ff8e629cb59de45efcfe5'

def compare_path(eq):
    if not eq.index.is_unique or not eq.index.is_monotonic_increasing or len(eq)<2:
        raise ValueError('calendar')
    x=np.r_[1000.,eq.to_numpy(float)]
    if not np.isfinite(x).all() or x.min()<=0:
        raise ValueError('invalid equity')
    r=x[1:]/x[:-1]-1
    vol=np.std(r,ddof=1)*np.sqrt(252)
    if vol<.05:raise ValueError('would need leverage')
    w=.05/vol
    ret=w*r
    if not np.isclose(np.std(ret,ddof=1)*np.sqrt(252),.05,rtol=0,atol=1e-12):
        raise ValueError('target missed')
    nav=1000*np.r_[1.,np.cumprod(1+ret)]
    years=((eq.index[-1]-eq.index[0]).days+1)/365.25
    weeks=pd.Series(np.diff(nav),index=eq.index).groupby(eq.index.to_period('W')).sum()
    return dict(days=len(eq),vol_original_pct=100*vol,weight_pct=100*w,
                vol_target_pct=5.,cagr_pct=100*((nav[-1]/1000)**(1/years)-1),
                dd_pct=100*max(1-nav/np.maximum.accumulate(nav)),
                end_usd=nav[-1],no5_net_usd=nav[-1]-1000-weeks.clip(lower=0).nlargest(5).sum())

def evaluate():
    raw=gzip.decompress((ROOT/'daily.csv.gz').read_bytes())
    if hashlib.sha256(raw).hexdigest()!=DIGEST:raise ValueError('changed data')
    df=pd.read_csv(io.BytesIO(raw),index_col='date',parse_dates=True,float_precision='round_trip')
    results=[]
    for era,cost,lag in product(['early','late'],['base','stress'],[1,2]):
        group=df[(df.era==era)&(df.cost==cost)&(df.lag==lag)]
        for model in ['RE134','RE81']:
            results.append(dict(era=era,cost=cost,lag=lag,model=model,**compare_path(group[model])))
    return pd.DataFrame(results)

if __name__=='__main__':print(evaluate().to_csv(index=False,float_format='%.8f'),end='')
