"""Frozen V12.61 ledger, no order interface. All dates in UTC."""
from pathlib import Path
from hashlib import sha256
from itertools import groupby
import pandas as pd
import numpy as np
from minutes import load
from lead import quarter

PIN='75b4582c39fa7d010a7fe186556486021c9154ed3f90c96dc34ddda3f01e6ee0'
DELAYS=(0,1,5,10,15,30)
def base():
    path=Path('../btc11-20/algo.csv')
    if sha256(path.read_bytes()).hexdigest()!=PIN:
        raise ValueError('BTC20 revision')
    d=pd.read_csv(path,parse_dates=['time'])
    if len(d)!=159 or (d.state==1).sum()!=62 or not (d.time.diff().dropna()>=pd.Timedelta('120min')).all():
        raise ValueError('schedule')
    return d

def reprice(d,p,f,lag):
    a=pd.DatetimeIndex(d.time)+pd.Timedelta(minutes=lag)
    b=a+pd.Timedelta(minutes=120)
    x,y=p.loc[a].values,p.loc[b].values
    funding=f.loc[b].values-f.loc[a].values
    r=pd.DataFrame(dict(time=d.time,state=d.state,delay=lag,entry=x,exit=y,funding=funding))
    for bp in (7,14):
        r[f'r{bp}']=(y-x-funding-(x+y)*bp/10000)/x
        if lag in (0,30):
            np.testing.assert_allclose(r[f'r{bp}'],d[f'r{lag}_{bp}'],rtol=0,atol=1e-11)
    return r

def sizes(t,x):
    ends=t+np.timedelta64(120,'m')
    weights=np.zeros(len(t))
    for i,at in enumerate(t):
        n=ends.searchsorted(at,side='left')
        if n>=30:
            weights[i]=quarter(x[:n])*n/(n+30)
    return weights

def capped(x,w):
    nav=[1000.]
    for r,f in zip(x,w,strict=True):
        nav.append(nav[-1]+min(1000.,nav[-1])*f*r)
    return np.array(nav)

def dd(path):
    return 100*np.max(1-path/np.maximum.accumulate(path))

def stats(x,t):
    w=sizes(t,x)
    nav=np.r_[1.,(1+x).cumprod()]
    k=capped(x,w)
    full=capped(x,np.ones_like(w))
    longest=max((len(list(g)) for loss,g in groupby(x<0) if loss),default=0)
    return dict(n=len(x),wins=int((x>0).sum()),loss_streak=longest,
        pct=(nav[-1]-1)*100,dd=dd(nav),capped_end=full[-1],capped_dd=dd(full),
        active=int((w>0).sum()),mean_factor=w.mean(),kelly_end=k[-1],kelly_dd=dd(k),
        matched_end=capped(x,np.full_like(w,w.mean()))[-1],
        no_best_pct=100*((1+np.delete(x,x.argmax())).prod()-1))

def analyze():
    d=base()
    prices,paid=load()
    rows,months,logs=[],[],[]
    for lag in DELAYS:
        r=reprice(d,prices,paid,lag)
        for arm,g in [('all',r),('btc',r[r.state==1].copy())]:
            t=g.time.to_numpy()+np.timedelta64(lag,'m')
            for bp in (7,14):
                x=g[f'r{bp}'].to_numpy()
                key=dict(delay=lag,arm=arm,bp=bp)
                rows.append(dict(**key,**stats(x,t)))
                if arm=='btc':
                    g[f'w{bp}']=sizes(t,x)
                    for m in range(1,12):
                        which=g.time.dt.month.to_numpy()==m
                        months.append(dict(**key,month=m,n=which.sum(),
                            pct=100*((1+x[which]).prod()-1),
                            excluded_pct=100*((1+x[~which]).prod()-1)))
            if arm=='btc':
                logs.append(g)
    return pd.DataFrame(rows),pd.DataFrame(months),pd.concat(logs)

if __name__=='__main__':
    s,m,r=analyze()
    s.to_csv('speed.csv',index=False,float_format='%.10g')
    m.to_csv('omit.csv',index=False,float_format='%.10g')
    for day,part in [('fast',r[r.delay<=5]),('slow',r[r.delay>5])]:
        part.to_csv(day+'.csv',index=False,float_format='%.12g')
