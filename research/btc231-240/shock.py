"""Fixed BTC trigger, UTC. No selection using subsequent prices."""
import sys,hashlib,zipfile
from pathlib import Path
import pandas as pd
from math import isfinite
sys.path.insert(0,str(Path('../btc171-180').resolve()))
from sources import fetch

def load(folder,name):
    digest,key=next(line.split() for line in Path('../'+folder+'/pins.txt').read_text().splitlines() if line.endswith('/'+name+'.zip'))
    p=Path('../'+folder+'/cache')/(name+'.zip')
    if not p.exists():
        p,_=fetch(key)
    if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
        raise ValueError(name)
    if 'fundingRate' in name:
        return pd.read_csv(p)
    with zipfile.ZipFile(p) as z:
        with z.open(z.namelist()[0]) as f:
            header=None if f.read(1).isdigit() else 0
    a=pd.read_csv(p,header=header,usecols=[0,1,2,3,4,5])
    a.columns=['ms','open','high','low','close','volume']
    a.index=pd.to_datetime(a.ms,unit='ms')
    m=pd.Timestamp(name[-7:]+'-01')
    if not a.index.equals(pd.date_range(m,m+pd.offsets.MonthBegin(),freq='15min' if '15m' in name else 'min',inclusive='left')):
        raise ValueError('calendar')
    return a

def minutes(prices):
    if len(prices)!=8 or not all(isfinite(x) and x>0 for x in prices):
        raise ValueError('prices')
    return next((15*i for i in range(1,8) if prices[i]<=prices[0]*.99),120)

def run(ref=None):
    a=pd.read_csv('../btc221-230/calendar.csv',parse_dates=['start'])
    out=[]
    for (s,y),d in a.groupby(['symbol',a.start.dt.year]):
        folder='btc211-220' if s=='DOT' else 'btc201-210' if y<2024 else 'btc171-180'
        ms=[f'{y}-{m:02}' for m in range(1,12)]
        btc=pd.concat(load('btc211-220','BTCUSDT-15m-'+m).close for m in [f'{y-1}-12']+ms)
        alt=pd.concat(load(folder,s+'USDT-1m-'+m) for m in ms)
        fund=pd.concat(load(folder,s+'USDT-fundingRate-'+m) for m in ms)
        fund.index=pd.to_datetime(fund.calc_time,unit='ms').dt.round('h')
        if fund.index.has_duplicates or fund.last_funding_rate.isna().any():
            raise ValueError('funding')
        paid=(fund.last_funding_rate*alt.open.loc[fund.index]).reindex(alt.index,fill_value=0).cumsum()
        for r in d.itertuples():
            t=r.start
            prices=btc.loc[pd.date_range(t-pd.Timedelta('16min'),periods=8,freq='15min')].tolist()
            m=minutes(prices)
            if ref and ref(prices)!=m:
                raise ValueError(t)
            v=t+pd.Timedelta(minutes=m)
            e=t+pd.Timedelta('120min')
            if min(alt.volume.loc[[v,t,e]])<=0:
                raise ValueError('zero volume')
            out.append(dict(symbol=s,start=t,warm=r.warm,minutes=m,opening=alt.open.at[t],
              early=alt.open.at[v],end=alt.open.at[e],paid=paid.at[v]-paid.at[t],full_paid=paid.at[e]-paid.at[t]))
    x=pd.DataFrame(out)
    if not ref:
        x.to_csv('events.csv',index=False,float_format='%.14g')
        x.groupby(['symbol','warm','minutes']).size().rename('n').to_csv('coverage.csv')
    return len(x)

if __name__=='__main__':
    print(run())
