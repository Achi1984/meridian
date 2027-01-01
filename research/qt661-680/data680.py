from pathlib import Path
import pandas as pd
import sys
sys.path.insert(0,str(Path('../btc171-180').resolve()))
from archives680 import collect,fetch,ThreadPoolExecutor

def orders(name='signals'):
    return pd.read_csv('../btc271-280/'+name+'.csv',parse_dates=['start','fund_at']).query('selected').copy()

def keys(d):
    for r in d.itertuples():
        s=r.symbol+'USDT'
        for t in (r.start,r.start+pd.Timedelta('120min')):
            yield f'daily/aggTrades/{s}/{s}-aggTrades-{t.date()}.zip'
            yield f'monthly/markPriceKlines/{s}/1m/{s}-1m-{t:%Y-%m}.zip' if t.strftime('%Y-%m')!='2026-12' else f'daily/markPriceKlines/{s}/1m/{s}-1m-{t.date()}.zip'

if __name__=='__main__':
    with ThreadPoolExecutor(14) as pool:
        list(pool.map(fetch,sorted(set(keys(orders(*sys.argv[1:]))))))
