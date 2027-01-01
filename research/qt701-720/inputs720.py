from pathlib import Path
import sys
import pandas as pd
sys.path.insert(0,str(Path('../qt661-680').resolve()))
from archives680 import fetch,collect,ThreadPoolExecutor

def trades():
    a=pd.read_csv('../qt661-680/ledger.csv',parse_dates=['start'])
    b=pd.read_csv('../qt681-700/ledger.csv',parse_dates=['start']).query('symbol=="XRP"').assign(side=-1)
    d=pd.concat([a,b])
    d=d[((d.symbol=='ALGO')&(d.side==1)|(d.symbol=='XRP')&(d.side==-1))&(d.start.dt.month<12)&(d.entry>0)].sort_values('start')
    if len(d)!=113 or d.net.isna().any() or d.start.diff().dropna().min()<pd.Timedelta('120min'):
        raise ValueError('calendar')
    return d

def keys(d):
    for r in d.itertuples():
        s=r.symbol+'USDT'
        for t in (r.start,r.start+pd.Timedelta('120min')):
            yield f'monthly/markPriceKlines/{s}/1m/{s}-1m-{t:%Y-%m}.zip'

if __name__=='__main__':
    with ThreadPoolExecutor(10) as pool:
        list(pool.map(fetch,sorted(set(keys(trades())))))
