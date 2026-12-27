"""Read-only RE134 replay. Run as a separate process with the frozen RE tree."""
from contextlib import chdir
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
import pandas as pd

SOURCES = """engine.py scores.csv ../re121130/experiment121.py ../re111120/run111.py
../re101110/run101.py ../re91100/study91.py ../re8190/portfolio.py ../re7680/experiment.py
../re6670/study.py ../re5665/indices.py ../re5665/ref57.py ../re5665/fetch.py ../re5665/breadth.csv"""
PIN = '8fec8bc34ab2226ca460aaf0b0a5dd077d8c8dcaba17ca5902f8f5cd6d1edb66'
MARKETS = 'ACWI.json DBC.json QUAL.json USMV.json btc.csv coinbase.csv fx.csv prices.parquet rates.csv yahoo.json'
END='2026-11-30'


def require():
    h=sha256()
    for path in SOURCES.split():
        h.update(sha256(Path(path).read_bytes()).digest())
    if h.hexdigest()!=PIN or not all(Path(f).is_file() for f in MARKETS.split()):
        raise ValueError('incomplete or changed RE archive')


def replay(e, data, cost, lag, usd):
    if usd not in (600,1000) or cost not in ('base','stress') or lag not in (2,3):
        raise ValueError('case')
    # RE134 is homogeneous apart from the fixed ETF fee. Adjust it in model
    # dollars so that it remains $0.35 ($0.70 stress) in actual dollars.
    scale=usd/1000
    fee,fixed=e.s.FEES[cost]
    try:
        e.s.FEES[cost]=(fee,fixed/scale)
        result=e.simulate(data,'RE134',cost,lag-1)
    finally:
        e.s.FEES[cost]=(fee,fixed)
    values=np.asarray(result[-1])*scale
    if not np.all(np.isfinite(values)&(values>0)):
        raise ValueError('invalid equity')
    return values, result


def compare(e,result,ref):
    eq,_,fees,orders,_,moved,*_=result
    metrics=(*e.p.metric(eq),fees,orders,moved)
    for k,v in zip('net cagr dd calmar vol no5 fees orders transferred'.split(),metrics,strict=True):
        if not np.isclose(v,ref[k],rtol=0,atol=1e-6):
            raise ValueError(('RE134 mismatch',k,v,ref[k]))


def run(root,out):
    out=out.resolve()
    sys.dont_write_bytecode=True
    with chdir(root):
        require()
        sys.path.insert(0,str(Path.cwd()))
        import engine as e
        if e.old.r.END!=END or any(last>END for _,last in e.s.ERAS.values()):
            raise ValueError('date guard')
        c,o,rate,btc,b,_=e.old.prev.inputs()
        if max(c.index.max(),btc.index.max())>pd.Timestamp(END):
            raise ValueError('beyond cutoff')
        ref=pd.read_csv('scores.csv').query("model=='RE134'").set_index(['era','cost','lag'])
        if len(ref)!=8 or not ref.index.is_unique:
            raise ValueError('reference coverage')
        logs=[]
        for era,(a,z) in e.s.ERAS.items():
            original=e.old.inputs(c,o,rate,btc,b,c.loc[a:z].index)
            dates=c.loc[max(a,'2016-01-01'):z].index
            data=e.old.inputs(c,o,rate,btc,b,dates)
            for mult,cost in enumerate(('base','stress'),1):
                for lag in (2,3):
                    _,old=replay(e,original,cost,lag,1000)
                    compare(e,old,ref.loc[(era,cost,lag-1)])
                    full,_=replay(e,data,cost,lag,1000)
                    small,_=replay(e,data,cost,lag,600)
                    logs.append(pd.DataFrame(dict(era=era,mult=mult,lag=lag,date=dates.date,
                                                  full=full,small=small)))
    pd.concat(logs).to_csv(out/'core.csv',index=False,float_format='%.12f')
    print('All eight original RE134 cases verified')


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
