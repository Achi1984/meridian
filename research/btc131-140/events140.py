"""BTC131–140 · UTC, an independent observation window each hour."""
from pathlib import Path
import csv,gzip,sys
from hashlib import sha256
from math import fsum,isfinite
import pandas as pd
import numpy as np
from marks140 import get,source
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/d) for d in ('btc101-110','btc111-120')]
from audit110 import peak
from path120 import archive
from intraday import leg


def signal(rows):
    if any(side not in ('buy','sell') or not isfinite(v) or v<=0 for _,side,v in rows):
        raise ValueError('bad liquidation')
    net=fsum(v if side=='sell' else -v for _,side,v in rows)
    side='sell' if net>0 else 'buy'
    if net==0 or peak([t for t,s,v in rows if s==side])<3:
        return 0
    return 1 if net>0 else -1


def windows(day,rows):
    start=day.value//1000
    buckets=[[] for _ in range(24)]
    for r in rows:
        t,seen=int(r['timestamp'])-start,int(r['local_timestamp'])-start
        h,offset=divmod(t,3600000000)
        if 0<=h<24 and offset<900000000 and 0<=seen-h*3600000000<900000000:
            if r['symbol']!='BTCUSDT' or r['exchange']!='binance-futures':
                raise ValueError('source')
            buckets[h].append((offset//1000000,r['side'],float(r['price'])*float(r['amount'])))
    return buckets


def settle(p,m,t,s,bp):
    times=pd.date_range(t+pd.Timedelta(minutes=20),periods=8,freq='5min')
    px=p.loc[times]
    mark=m.loc[times]
    if not px.volume.iloc[[0,-1]].gt(0).all() or mark[['open','low','high']].isna().any().any():
        raise ValueError(t)
    extreme=mark.low if s==1 else mark.high
    return leg(s,3,bp/10000,px.open.iloc[0],px.open.iloc[-1],
               np.r_[extreme.iloc[:-1],mark.open.iloc[-1]],np.zeros(8))[0]


def run(ref=None):
    rows=[]
    cache=None
    pins=Path('marks.txt').read_text().splitlines()
    for line in (ROOT/'btc101-110/pins.txt').read_text().splitlines():
        digest,name=line.split()
        path=ROOT/'btc101-110'/name
        if sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError(name)
        day=pd.Timestamp(path.stem)
        if cache!=day.year:
            p=archive(day.year,'BTC','klines')
            cache=day.year
        url=source('BTC','markPriceKlines',path.stem[:7])
        file,h=get(url)
        if h+' '+url not in pins:
            raise ValueError(url)
        m=pd.read_csv(file)
        m.index=pd.to_datetime(m.open_time,unit='ms')
        if not m.index.is_unique:
            raise ValueError(url)
        with gzip.open(path,'rt') as f:
            buckets=windows(day,csv.DictReader(f))
        for hour,b in enumerate(buckets):
            t=day+pd.Timedelta(hours=hour)
            side=signal(b)
            if ref and ref(b)!=side:
                raise ValueError(t)
            ix=pd.date_range(end=t,periods=21,freq='D')
            q=sum(p.quote.loc[ix+pd.Timedelta(minutes=k)].to_numpy() for k in (0,5,10))
            if not np.isfinite(q).all() or min(q)<0 or np.median(q[:-1])<=0:
                raise ValueError(t)
            ratio=q[-1]/np.median(q[:-1])
            r=dict(time=t,reports=len(b),zero_history=int(sum(q[:-1]==0)),side=side,volume_ratio=ratio,passed=int(ratio>=1))
            for bp in (11,22):
                r['r'+str(bp)]=settle(p,m,t,side,bp) if side else None
            rows.append(r)
    a=pd.DataFrame(rows)
    if len(a)!=840 or not a.time.is_unique:
        raise ValueError('coverage')
    if not ref:
        a.to_csv('events.csv',index=False,float_format='%.14g')
    print(len(a),sum(a.side!=0),sum(a.reports==0))

if __name__=='__main__':
    run()
