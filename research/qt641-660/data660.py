from pathlib import Path
import pandas as pd
import sys
sys.path.insert(0,str(Path('../btc171-180').resolve()))
from sources import collect

def orders():
    a=pd.read_csv('../qt601-620/ledger.csv',parse_dates=['start'])
    x=a.query("symbol=='DOT' and not failed and cost==1")
    b=pd.read_csv('../btc231-240/events.csv',parse_dates=['start'])
    d=x.merge(b,on=['start','symbol'],validate='one_to_one',suffixes=('','_btc'))
    if len(d)!=113:
        raise ValueError('calendar')
    return d

def files():
    days={str((t+pd.Timedelta(minutes=m)).date()) for t in orders().start for m in (0,120)}
    return collect(f'daily/aggTrades/DOTUSDT/DOTUSDT-aggTrades-{day}.zip' for day in days)

if __name__=='__main__':
    print(len(files()))
