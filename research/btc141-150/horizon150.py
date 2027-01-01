"""One BTC position at a time. Store funding and worst maintenance headroom terms."""
import os,sys
from pathlib import Path
import pandas as pd
import numpy as np
from sources150 import ROOT,days,source,get,daily,fetch
sys.path.insert(0,str(ROOT/'btc111-120'))
from path120 import archive

H=(35,120,240,720)

def schedule(times,minutes):
    free=pd.Timestamp.min
    for t in times:
        if t>free:
            yield t
            free=t+pd.Timedelta(minutes=minutes)

def lookup(folder,url,manifest):
    cwd=Path.cwd()
    try:
        os.chdir(folder)
        file,h=get(url)
        if h+' '+url not in Path(manifest).read_text().splitlines():
            raise ValueError(url)
        return pd.read_csv(file)
    finally:
        os.chdir(cwd)

def load_day(day):
    folder=ROOT/'btc141-150'
    raw=lookup(folder,source('BTC','fundingRate',day[:7]),'pins.txt')
    m=lookup(ROOT/'btc131-140',source('BTC','markPriceKlines',day[:7]),'marks.txt')
    m.index=pd.to_datetime(m.open_time,unit='ms')
    if not m.index.is_unique:
        raise ValueError('marks')
    stamp=pd.to_datetime(raw.calc_time,unit='ms')
    f=raw.last_funding_rate.copy()
    f.index=stamp.dt.round('h')
    expected=pd.date_range(day,periods=5,freq='8h')
    if (not f.index.is_unique or (stamp-stamp.dt.round('h')).abs().max()>pd.Timedelta(minutes=1)
        or not (raw.funding_interval_hours==8).all() or not np.isfinite(f.reindex(expected)).all()):
        raise ValueError('funding calendar '+day)
    url=daily(day,'metrics')
    if fetch(url) not in Path('pins.txt').read_text().splitlines():
        raise ValueError('OI revision')
    o=pd.read_csv(folder/'data'/url.split('/')[-1])
    o.index=pd.to_datetime(o.create_time)
    if not o.index.is_unique or not (o.symbol=='BTCUSDT').all():
        raise ValueError('OI')
    return m,f,o.sum_open_interest

def net(row,entry,fee,bp):
    s=row['side']
    # Worst equity after maintenance, scaled by the entry price.
    if entry*(1-3*(s+fee/10000))+row['floor'+str(bp)]<=0:
        return -1.
    return 3*(s*(row['exit']-entry-row['carry'])-entry*fee/10000-row['exit']*bp/10000)/entry

def build(ref=None,paired=False):
    e=pd.read_csv(ROOT/'btc131-140/events.csv',parse_dates=['time']).set_index('time')
    if len(e)!=840 or not e.index.is_unique or not e.index.is_monotonic_increasing:
        raise ValueError('calendar')
    e=e[e.side!=0]
    rows=[]
    for year in (2024,2025,2026):
        p=archive(year,'BTC','klines')
        for d in days:
            if int(d[:4])!=year:
                continue
            m,f,o=load_day(d)
            funding=[(t.value//1000000,float(m.at[t,'open']),float(f[t])) for t in pd.date_range(d,periods=5,freq='8h')]
            for h in H:
                for t in schedule(e.loc[d].index,720 if paired else h):
                    s=int(e.at[t,'side'])
                    start=t+pd.Timedelta(minutes=20)
                    end=start+pd.Timedelta(minutes=h)
                    ix=pd.date_range(start,end,freq='5min')
                    mark=m.loc[ix]
                    px=p.loc[start]
                    price=p.at[end,'open']
                    if not (px.volume>0 and p.at[end,'volume']>0 and mark[['open','low','high']].gt(0).all().all()):
                        raise ValueError(t)
                    carry=(mark.open*f.reindex(ix,fill_value=0)).cumsum().to_numpy()
                    if ref and abs(ref(start.value//1000000,end.value//1000000,funding)-carry[-1])>1e-8:
                        raise ValueError('funding mismatch')
                    a,b=o.reindex([t+pd.Timedelta(minutes=k) for k in (5,15)])
                    known=np.isfinite([a,b]).all() and min(a,b)>0
                    last=f.asof(t+pd.Timedelta(minutes=15))
                    r=dict(time=t,h=h,side=s,down=int(b<a) if known else -1,oi05=a,oi15=b,
                           last=last,favorable=int(last*s<0),opening=px.open,low=px.low,high=px.high,
                           exit=price,carry=carry[-1],payments=int(ix.isin(f.index).sum()))
                    adverse=np.r_[(mark.low if s==1 else mark.high).iloc[:-1],mark.open.iloc[-1],price]
                    for bp in (11,22):
                        r['floor'+str(bp)]=3*min((s-.005-bp/10000)*adverse-s*np.r_[carry,carry[-1]])
                        r['r'+str(bp)]=net(r,px.open,bp,bp)
                        if h==35 and abs(r['r'+str(bp)]-e.at[t,'r'+str(bp)])>1e-10:
                            raise ValueError('baseline')
                    rows.append(r)
    x=pd.DataFrame(rows)
    print(x.groupby('h').size(),sum(x.down<0))
    if paired:
        return x
    if not ref:
        for h,z in x.groupby('h'):
            z.to_csv('h%d.csv'%h,index=False,float_format='%.14g')

if __name__=='__main__':
    build()
