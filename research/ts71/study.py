"""TS75–79. Frozen historical models only."""
from pathlib import Path
import math, json, hashlib, gzip, io
from itertools import product
import numpy as np
import pandas as pd
from capture import assess,ROOT
from depth import walk

def risk(path,rate):
    if (len(path)<255 or not path.index.is_monotonic_increasing or not path.index.is_unique
        or not np.isfinite(path).all() or min(path)<=0):
        raise ValueError('bad path')
    eq=np.r_[1000.,path.to_numpy()]
    r=eq[1:]/eq[:-1]-1
    vol=pd.Series(r).rolling(252).std(ddof=1).shift(2).to_numpy()*math.sqrt(252)
    weights=np.minimum(1,.05/np.maximum(vol[253:],1e-14))
    drift=fees=0
    nav=[1000.]
    for i,w in enumerate(weights,253):
        charge=rate*abs(w-drift)
        next_value=w*(1+r[i])
        if i==len(r)-1:
            charge+=rate*next_value
        multiplier=1+w*r[i]-charge
        drift=next_value/multiplier
        fees+=nav[-1]*charge
        nav.append(nav[-1]*multiplier)
    nav=np.array(nav)
    days=(path.index[-1]-path.index[253]).days+1
    return dict(start=str(path.index[253].date()),end=str(path.index[-1].date()),n=len(weights),
                cagr=100*((nav[-1]/1000)**(365.25/days)-1),
                volatility=np.std(np.diff(nav)/nav[:-1],ddof=1)*math.sqrt(252)*100,
                drawdown=100*np.max(1-nav/np.maximum.accumulate(nav)),
                end_usd=nav[-1],extra_cost_usd=fees,avg_pct=100*weights.mean()), weights

def checked(p,h):
    b=(ROOT/p).read_bytes()
    if p.endswith('.gz'):
        b=gzip.decompress(b)
    if hashlib.sha256(b).hexdigest()!=h:
        raise ValueError(p)
    return pd.read_csv(io.BytesIO(b),float_precision='round_trip')

def pairs():
    df=checked('../ts61/daily.csv.gz','3cc00f4d7f91889ce8a65261dc6027529b580a7f006ff8e629cb59de45efcfe5')
    df.index=pd.to_datetime(df.date)
    rows=[]
    for era,cost,lag in product(['early','late'],['base','stress'],[1,2]):
        d=df[(df.era==era)&(df.cost==cost)&(df.lag==lag)]
        for model in ['RE134','RE81']:
            stats,_=risk(d[model],.001 if cost=='base' else .002)
            rows.append(dict(era=era,cost=cost,lag=lag,model=model,**stats))
    return pd.DataFrame(rows)

def budget():
    m=checked('momentum.csv','ff4ce8d34aedcc55008143188956bfbeb69472c0fa3b1614076782c5558de1f1')
    a=checked('../qf31/allocation.csv','fce78a614665696a7bae417e027af1e9779cfdebec635071b6de83bcc18c5ef9')
    start=pd.to_datetime(a.start.min(),unit='ms',utc=True)
    end=pd.to_datetime(a.end.max(),unit='ms',utc=True)
    m.entry=pd.to_datetime(m.entry,utc=True)
    if not (m.entry.max()+pd.Timedelta(days=7)<start):
        raise ValueError('requires synchronous reanalysis')
    result={'paper_start':str(start),'paper_end':str(end),'simultaneous_history_hours':0,
            'combined_pnl':None,'combined_peak':None}
    for model,d in m.groupby('model'):
        groups=d.groupby('entry')
        gross=groups.weight.apply(lambda w:w.abs().sum())
        if len(gross)!=53 or not (groups.size()==4).all() or not gross.isin([.75,1]).all() or not (groups.weight.sum()==1-gross).all():
            raise ValueError('momentum')
        result[model]=dict(first=str(gross.index.min()),until=str(gross.index.max()+pd.Timedelta(days=7)),
                           weeks=len(gross),gross_max_usdt=float(gross.max()*1000),gross_min_usdt=float(gross.min()*1000),net_max_usdt=float(groups.weight.sum().max()*1000),cash_weeks=int((gross<1).sum()))
    for k in ['original','joint']:
        peak=max(float(a.loc[(a.start<=t)&(t<a.end),k].sum()) for t in a.start)
        result[k]=dict(peak=round(peak,8),room_at_peak=max(0.,1000-peak))
    return result

def report():
    rows=[]
    for x in json.loads((ROOT/'probes.json').read_text()):
        for side in ['buy','sell']:
            rows.append(dict(asset=x['instrument'],**assess(x,side,1000 if x['instrument'].startswith('ALGO') else 100)))
    deeper=[dict(asset=x['instrument'],**walk(x,side,1000 if x['instrument'].startswith('ALGO') else 100))
            for x in json.loads((ROOT/'depth.json').read_text()) for side in ['buy','sell']]
    return dict(probes=rows,depth=deeper,budget=budget(),verified_forward_trades=0,forward_net=None)

if __name__=='__main__':
    pairs().to_csv(ROOT/'comparison.csv',index=False,float_format='%.8f')
    (ROOT/'summary.json').write_text(json.dumps(report(),indent=2,allow_nan=False)+'\n')
