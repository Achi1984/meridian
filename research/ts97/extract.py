"""Rebuild from separate #2898 research/re131140 with original source inputs."""
from itertools import product
from pathlib import Path
import sys
import pandas as pd

def switches(plan,etf,btc):
    # RE134 invests max(.25,q-.25) in the ETF basket and 50*trend in BTC.
    return {i:(q if etf else .75,b,t if btc else 0.,*rest)
            for i,(q,b,t,*rest) in plan.items()}

def build(e):
    c,o,r,_=e.p.load()
    bitcoin=e.old.r.sources()['coinbase']
    breadth=pd.read_csv('../re5665/breadth.csv',index_col=0,parse_dates=True).breadth
    rows=[]
    for era,(a,z) in e.s.ERAS.items():
        dates=c.loc[a:z].index
        data=e.old.inputs(c,o,r,bitcoin,breadth,dates)
        for cost,lag in product(['base','stress'],[1,2]):
            df=pd.DataFrame(index=dates)
            for etf,btc in product([0,1],repeat=2):
                plan=switches(data[-1],etf,btc)
                for i,row in plan.items():
                    q,t=e.instructions('RE134',data[-1][i])
                    expected=(q if etf else .5,t if btc else 0.)
                    if e.instructions('RE134',row)!=expected:
                        raise ValueError('unexpected instruction')
                path=e.simulate((*data[:-1],plan),'RE134',cost,lag)[0]
                df[f'E{etf}B{btc}']=path
            rows.append(df.assign(era=era,cost=cost,lag=lag))
    return pd.concat(rows).rename_axis('date')

if __name__=='__main__':
    sys.path.insert(0,str(Path.cwd()))
    import engine
    build(engine).to_csv(sys.argv[1],float_format='%.12f',lineterminator='\n')
