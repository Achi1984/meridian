from pathlib import Path
import sys
sys.path.insert(0,str(Path('../qt701-720').resolve()))
from inputs720 import keys,collect,pd,trades
from replay680 import windows

def data():
    d=pd.read_csv('../btc291-300/phase.csv',parse_dates=['start','fund_at'])
    return d.sort_values('start').reset_index(drop=True)

def archives(d):
    yield from keys(trades())
    for r in d.itertuples():
        s=r.symbol+'USDT'
        for t in (r.start,r.start+pd.Timedelta('120min')):
            yield f'daily/aggTrades/{s}/{s}-aggTrades-{t.date()}.zip'

def extract():
    d=data()
    files=collect(archives(d))
    blocks=[]
    for (s,t),z in windows(d,files):
        x=z.loc[:t.value//10**6+59999]
        blocks.append(x.assign(symbol=s,slot=t))
    a=pd.concat(blocks)
    if a.duplicated(['symbol','id']).any():
        raise ValueError('duplicate')
    a.to_csv('windows.csv.gz',index=True)
    print(len(a))

if __name__=='__main__':
    extract()
