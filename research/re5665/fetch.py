from pathlib import Path
import hashlib,subprocess
import pandas as pd
import numpy as np
from datetime import datetime

URL='https://github.com/Johnbrick123/sp500-data/releases/download/snapshot-2026-12/'
DIGEST={'prices':'d078a56d7b1c36ebe5119023adc65dbce778eabf29304529607d8be417e6b395',
        'members':'d36206ec1565084529e4fd49021bdde403766699ad937d33746877a149975c10'}

def files():
    for k,h in DIGEST.items():
        p=Path(k+'.parquet')
        if not p.exists():
            subprocess.run(['curl','-fsSL','--retry','2',URL+p.name,'-o',str(p)],check=True)
        with p.open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!=h: raise ValueError(k)

def universe():
    files()
    bounds=[('date','>=',datetime(2012,12,1)),('date','<=',datetime(2026,11,30))]
    prices=pd.read_parquet('prices.parquet',columns=['date','ticker','adj_close','open','close'],filters=bounds)
    members=pd.read_parquet('members.parquet',filters=bounds)
    prices['ao']=prices.adj_close*(prices.open/prices.close)
    c=prices.pivot(index='date',columns='ticker',values='adj_close').sort_index().loc['2013':]
    c=c[c.SPY.notna()]
    o=prices.pivot(index='date',columns='ticker',values='ao').reindex(c.index)
    m=members.assign(active=True).pivot(index='date',columns='ticker',values='active').notna()
    m=m.reindex(columns=c.columns.union(m.columns),fill_value=False).reindex(c.index,method='ffill')
    c=c.reindex(columns=m.columns)
    o=o.reindex(columns=m.columns)
    assert c.index.max()==pd.Timestamp('2026-11-30') and m.sum(axis=1).between(495,510).all()
    assert c[['SPY','QQQ']].notna().all().all() and o[['SPY','QQQ']].gt(0).all().all()
    return c,o,m

def breadth(c,m):
    avg=c.rolling(200).mean()
    ok=m & avg.notna() & c.gt(0)
    coverage=ok.sum(axis=1)/m.sum(axis=1)
    ratio=((c>avg)&ok).sum(axis=1)/ok.sum(axis=1)
    return pd.DataFrame(dict(members=m.sum(axis=1),valid=ok.sum(axis=1),coverage=coverage,breadth=ratio.where(coverage>=.95)))

if __name__=='__main__':
    c,o,m=universe()
    print(c.shape,breadth(c,m).loc['2015':].describe())
    print('missing', (m & c.isna()).sum().sum(), (m & o.isna()).sum().sum())
