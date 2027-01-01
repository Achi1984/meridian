"""Reprice original baskets at 00:20 and 04:05, always same exit."""
from pathlib import Path
import sys
import pandas as pd
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'btc111-120'))
from path120 import archive
from study90 import payoff

def run():
    events=pd.read_csv(root/'btc81-90/events90.csv')
    old=pd.read_csv(root/'btc81-90/portfolios.csv').set_index(['date','bp'])
    rows=[]
    for year in (2025,2026):
        group=events[(events.reason=='observed') & events.date.str.startswith(str(year))]
        coins=sorted(set(','.join(group.top3).split(',')))
        data={c:[archive(year,c,k) for k in ('klines','markPriceKlines','fundingRate')] for c in coins}
        for e in group.itertuples():
            names=e.top3.split(',')
            if len(set(names))!=3 or len(names)!=3:
                raise ValueError(e.date)
            day=pd.Timestamp(e.date)
            for m in (20,245):
                start=day+pd.Timedelta(minutes=m)
                end=day+pd.Timedelta(minutes=4340)
                for bp in (11,22):
                    rs=[]
                    for c in names:
                        x,mark,f=[a.loc[start:end] for a in data[c]]
                        if not x.volume.iloc[0]>0 or len(x)!=(4340-m)//5+1 or any(a.isna().any().any() for a in (x,mark,f)):
                            raise ValueError((c,e.date))
                        ret,_,hit,_,_=payoff(e.side,bp,x,mark,f)
                        rs.append(ret)
                        rows.append(dict(date=e.date,side=e.side,minute=m,bp=bp,coin=c,ret=ret,hit=hit))
                    if m==20 and abs(np.mean(rs)-old.loc[(e.date,bp),'hold'])>1e-10:
                        raise ValueError('baseline')
    pd.DataFrame(rows).to_csv('legs.csv',index=False)

if __name__=='__main__':
    run()
