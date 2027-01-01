from pathlib import Path
import sys
import pandas as pd
sys.path.insert(0,str(Path('../btc171-180').resolve()))
from sources import fetch,ThreadPoolExecutor

def key(sym,t):
    return f'daily/metrics/{sym}USDT/{sym}USDT-metrics-{t:%Y-%m-%d}.zip'

def keys(d):
    return sorted({key(r.symbol,r.start-pd.Timedelta(minutes=m)) for r in d.itertuples() for m in (6,21)})

if __name__=='__main__':
    d=pd.read_csv('../btc181-190/transfer.csv',parse_dates=['start'])
    with ThreadPoolExecutor(9) as pool:
        list(pool.map(fetch,keys(d[d.state==1])))
