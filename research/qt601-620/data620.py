from pathlib import Path
import sys,pandas as pd
sys.path.insert(0,str(Path('../btc171-180').resolve()))
from sources import collect

def keys():
    a=pd.read_csv('../btc191-200/panel.csv')
    return sorted({f'daily/aggTrades/{s}USDT/{s}USDT-aggTrades-{t[:10]}.zip' for s,t in zip(a.symbol,a.start) if s in ('ADA','XLM')})

if __name__=='__main__':
    print(len(collect(keys())))
