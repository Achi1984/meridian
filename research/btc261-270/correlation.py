"""One causal correlation per eligible start, UTC."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path('../btc231-240').resolve()))
from shock import load

def corr(a,b):
    x=np.array([a,b],float)
    if x.shape!=(2,97) or not np.isfinite(x).all() or x.min()<=0:
        raise ValueError('prices')
    r=x[:,1:]/x[:,:-1]-1
    if np.any(np.ptp(r,axis=1)==0):
        raise ValueError('constant')
    return float(np.corrcoef(r)[0,1])

def closes(sym,y):
    src='btc211-220' if sym=='DOT' else 'btc201-210' if y<2024 else 'btc171-180'
    months=[f'{y-1}-12']+[f'{y}-{m:02}' for m in range(1,12)]
    return pd.concat(load(src,sym+'USDT-1m-'+m).close.resample('15min',label='right').last() for m in months)

def run(ref=None):
    a=pd.read_csv('../btc251-260/strength.csv',parse_dates=['start'])
    a=a[a.symbol.isin(['ALGO','DOT'])]
    rows=[]
    for y,g in a.groupby(a.start.dt.year):
        alt,other=closes('ALGO',y),closes('DOT',y)
        for t,z in g.groupby('start'):
            ix=pd.date_range(end=t-pd.Timedelta('1min'),periods=97,freq='15min')
            x,w=alt.loc[ix].tolist(),other.loc[ix].tolist()
            rho=corr(x,w)
            if ref and abs(rho-ref(x,w))>1e-10:
                raise ValueError('reference')
            if not z.joint.eq(len(z)==2).all():
                raise ValueError('schedule')
            rows.append(dict(start=t,rho=rho,budget=1/(1+max(0,rho)),joint=len(z)==2))
    d=pd.DataFrame(rows)
    if len(d)!=463 or d.joint.sum()!=53:
        raise ValueError('coverage')
    if not ref:
        d.to_csv('rho.csv',index=False,float_format='%.15g')
        d.groupby([d.start.dt.year.rename('year'),'joint']).agg(n=('rho','size'),median=('rho','median'),
          minimum=('rho','min'),maximum=('rho','max'),budget=('budget','median')).to_csv('years.csv')
    return len(d)

if __name__=='__main__':
    print(run())
