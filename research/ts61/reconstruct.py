"""Run from research/re131140 in the separate #2898 checkout, providing output CSV path.
Requires prices.parquet, btc.csv, coinbase.csv, yahoo.json and rates.csv per the upstream docs.
Only ETF, interest, breadth and Coinbase-chain inputs used by the original two models are read.
"""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path.cwd()))
import engine as e

def reconstruct():
    c,o,r,_ = e.p.load()
    btc=e.old.r.sources()['coinbase']
    breadth=pd.read_csv('../re5665/breadth.csv',index_col=0,parse_dates=True).breadth
    ref=pd.read_csv('scores.csv').set_index(['era','model','cost','lag'])
    target=pd.read_csv('targets.csv',parse_dates=['first_open']).set_index(['era','first_open'])
    rows=[]
    for era,(a,z) in e.s.ERAS.items():
        dates=c.loc[a:z].index
        data=e.old.inputs(c,o,r,btc,breadth,dates)
        for t,row in data[-1].items():
            for m in ['RE134','RE81']:
                assert e.instructions(m,row)[0]==target.loc[(era,dates[t]),m]
        for cost in ['base','stress']:
            for lag in [1,2]:
                path=pd.DataFrame(index=dates)
                for m in ['RE134','RE81']:
                    eq,last,fees,n,_,moved,*_=e.simulate(data,m,cost,lag)
                    metrics=[*e.p.metric(eq),fees,n,moved]
                    expected=ref.loc[(era,m,cost,lag),'net cagr dd calmar vol no5 fees orders transferred'.split()].astype(float)
                    np.testing.assert_allclose(metrics,expected,rtol=0,atol=5.1e-8)
                    path[m]=eq
                rows.append(path.assign(era=era,cost=cost,lag=lag))
    pd.concat(rows).rename_axis('date').to_csv(sys.argv[1],index=True,float_format='%.12f')

if __name__=='__main__':reconstruct()
