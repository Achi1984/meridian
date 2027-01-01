import pandas as pd
from pathlib import Path
import sys
sys.path.insert(0,str(Path('../btc171-180').resolve()))
from sources import collect

def keys():
    a=pd.read_csv('../btc191-200/panel.csv')
    for s,t in set(zip(a.symbol,a.start.str[:10])):
        if s in ('DOT','XRP'):
            yield f'daily/aggTrades/{s}USDT/{s}USDT-aggTrades-{t}.zip'
        if s in ('ALGO','DOT','XRP'):
            m=t[:7]
            yield f'monthly/klines/{s}USDT/1m/{s}USDT-1m-{m}.zip'
            if t.endswith('-01'):
                m=str((pd.Timestamp(t)-pd.Timedelta(days=1)).date())[:7]
                yield f'monthly/klines/{s}USDT/1m/{s}USDT-1m-{m}.zip'
if __name__=='__main__':
    collect(keys())
