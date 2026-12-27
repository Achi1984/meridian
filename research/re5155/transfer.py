"""Exploratory spot-price proxies only. See README for sources and limitations."""
import hashlib
import subprocess
from pathlib import Path
import numpy as np
import pandas as pd
from study import scores

ROOT='https://raw.githubusercontent.com/'
SNOW='TheSnowGuru/nasdaq-sp500-Futures-Financial-Time-series-Tick-Bar-Data/8a84bebe3255fdec2ad9f1936b8a47e4b71df050/'
SPY='5min_data_SPY_2015_to_2024.csv'
SOURCES={
 'SPY':(SPY,'BrianWeiss1/StockList/91c2fc9271c0b080c0b01e911f353972ae6ce185/'+SPY,'f4e3812aef3f868fe7473348fbdac6dddc39a8a6e43b620da4366c9db22e14f5'),
 'QQQ':('QQQ.csv','lvrusu/QQQ_price_data/e6be97d8326b30f7c737204f4a5a586afdbb1600/QQQ5m_regular_raw_01_01_2000_to_04_10_2024.csv','dbf766ae54b8d3c9c934b8dd9aac8630b12fe958f15f1eda90f65675b5fa4c63'),
 'XAUUSD':('XAUUSD_M5.csv',SNOW+'commodities/gold/XAUUSD_M5.csv','38a607b4d9854a60d182ba7c1e53236ef07477ed296fc282fec3634c3219b604'),
 'EURUSD':('EURUSD_M5.csv',SNOW+'forex/eurusd/EURUSD_M5.csv','299575bf1bece02388305949b053dfe0aad72fca452940557de2d0fced3ae2c5')}


def read(sym):
    name,url,digest=SOURCES[sym]
    f=Path(name)
    if not f.exists():
        raw=subprocess.check_output(['curl','-fsSL','--retry','2',ROOT+url])
        if sym=='QQQ':
            lines=raw.decode().splitlines()
            raw=('\n'.join([lines[0]]+[x for x in lines[1:] if '2015-'<=x<'2025-'])+'\n').encode()
        f.write_bytes(raw)
    assert hashlib.sha256(f.read_bytes()).hexdigest()==digest
    us=sym in ('QQQ','SPY')
    a=pd.read_csv(f,sep=',' if us else '\t').drop_duplicates()
    a.index=pd.to_datetime(a.iloc[:,0])
    assert a.index.is_unique and a.index.is_monotonic_increasing
    assert (a.Open>0).all() and (a.Close>0).all()
    if us:
        a=a.between_time('09:30','15:55')
        t=a.index
        # Avoid shortened sessions and incomplete regular days.
        short=((t.month==7)&(t.day==3))|((t.month==12)&(t.day==24))|((t.month==11)&(t.day>=23)&(t.day<=29)&(t.weekday==4))
        a=a[~short & (t.weekday<5)]
        a=a[a.groupby(a.index.normalize()).Open.transform('size')==78]
    return a.loc['2015':'2024',['Open','Close']]


def simulate(d):
    # Consecutive 5m bars only. No jump over a session boundary.
    x=d.Close.to_numpy()
    o=d.Open.to_numpy()
    idx=d.index
    valid=np.r_[0,np.cumsum(np.diff(idx.asi8)!=300000000000)]
    ends=np.arange(15,len(d))
    ends=ends[(idx[ends].minute%15==0)&(valid[ends-15]==valid[ends])]
    w=x[ends[:,None]+np.arange(-13,0,3)]
    span=w.max(axis=1)/w.min(axis=1)-1
    med=pd.Series(span).shift().rolling(100).median().values
    order=w.argmin(axis=1)<w.argmax(axis=1)
    for label,limit in [('fixed',.03),('scaled',2*med)]:
        raw=ends[order & (span>limit+1e-12)]
        ids=[]
        free=0
        for i in raw:
            if i<free or i+9>=len(d) or valid[i]!=valid[i+9]: continue
            ids.append(i)
            free=idx.searchsorted(idx[i]+pd.Timedelta(minutes=75))
        for bp in (1,3):
            cash=1000.
            trades=[]
            curve=[cash]
            for i in ids:
                q=cash/o[i+3]/(1+bp/10000)
                curve.extend(q*x[i+3:i+9])
                value=q*o[i+9]*(1-bp/10000)
                trades.append((idx[i+9],value-cash))
                cash=value
                curve.append(cash)
            n,_,net,dd,no5,weeks=scores(np.asarray(curve),trades,0,1000)
            yield label,bp,n,net,dd,no5,weeks


if __name__=='__main__':
    rows=[]
    for sym in SOURCES:
        a=read(sym)
        for start,end in [('2015','2019'),('2020','2024')]:
            d=a.loc[start:end]
            if d.empty: continue
            for result in simulate(d):
                rows.append([sym,d.index[0],d.index[-1],len(d),*result])
    pd.DataFrame(rows,columns='symbol start end bars model bp n net dd_pct no5 no5weeks'.split()).to_csv('transfer.csv',index=False,float_format='%.5f')
