"""TS87–89. Offline. Never mix returns across the two data sources."""
from pathlib import Path
import json
import pandas as pd
import numpy as np
from ts41_rules import scores,positions,settle,DAY
from retrieve import D,T,END
ROOT=Path(__file__).resolve().parent
MON=pd.date_range('2026-12-07',periods=4,freq='7D',tz='UTC')
DATES=pd.date_range('2026-09-01',periods=120,tz='UTC')

def choose(prices,volumes):
    flags=(prices.rolling(98).count()==98)&(volumes.shift().rolling(30).median()>=1e7)
    picks=[]
    for t in MON:
        use=flags.loc[t].copy()
        use.loc[['BTCUSDT','ETHUSDT']]=True
        p=prices.loc[t-97*DAY:t,use].rename(columns={'BTCUSDT':'BTC','ETHUSDT':'ETH'})
        ranks=scores(p.pct_change(fill_method=None).iloc[1:])
        for model in ranks:
            for symbol,w in positions(ranks[model]).items():
                picks.append((t+DAY,model,symbol,w,ranks.loc[symbol,model],len(ranks)))
    return pd.DataFrame(picks,columns=['entry','model','symbol','weight','score','pool'])

def read_panel():
    u=pd.read_csv(ROOT/'universe.csv',keep_default_na=False)
    names=u[u.candidate==1].symbol.tolist()
    if names!=sorted(set(names)) or len(names)!=521:raise ValueError('scope')
    results=[]
    for name,dates in [('opens',DATES),('turnover',DATES[67:118])]:
        matrix=pd.read_csv(ROOT/(name+'.csv.gz'),index_col=0,parse_dates=True,float_precision='round_trip')
        if list(matrix.columns)!=names or not matrix.index.equals(dates):
            raise ValueError('axis')
        if ((matrix<=0)|np.isinf(matrix)).any().any():raise ValueError('range')
        results.append(matrix.reindex(DATES))
    return results

if __name__=='__main__':
    choose(*read_panel()).to_csv(ROOT/'picks.csv',index=False)
