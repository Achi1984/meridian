from pathlib import Path
import sys
import pandas as pd
sys.path.insert(0,str(Path('../btc171-180').resolve()))
from sources import fetch,collect,ThreadPoolExecutor

def keys(d):
    return sorted({f'daily/aggTrades/{s}USDT/{s}USDT-aggTrades-{t[:10]}.zip' for s,t in zip(d.symbol,d.start)})

if __name__=='__main__':
    with ThreadPoolExecutor(12) as pool:
        list(pool.map(fetch,keys(pd.read_csv('../btc201-210/ledger.csv').query('state==1'))))
