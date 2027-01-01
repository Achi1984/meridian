"""BTC111–120 · Fixed-clock diagnostics."""
import os,sys
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/d) for d in ('btc81-90','btc71-80','btc02-10','btc-lead')]
from study90 import load,SOURCES

def archive(year,symbol,kind):
    old=Path.cwd()
    try:
        os.chdir(SOURCES[year][0])
        return load(year,symbol,kind)
    finally:
        os.chdir(old)

def state(s,b,p):
    x=np.asarray(p,dtype=float)
    if s not in (-1,1) or not np.isfinite(b) or b<=0 or x.ndim!=1 or not len(x) or not np.isfinite(x).all() or min(x)<=0:
        raise ValueError('bad path')
    back=s*(x-b)<=0
    return 'inside' if back[-1] else ('reclaimed' if back.any() else 'held')

def paths():
    e=pd.read_csv(ROOT/'btc81-90/events90.csv')
    labels=pd.read_csv(ROOT/'btc101-110/labels.csv')
    keys=['date','side','reason','failed72']
    if not e[keys].equals(labels[keys]) or e.date.duplicated().any():
        raise ValueError('calendar')
    e['down']=labels.down
    for year,g in e.groupby(e.date.str[:4]):
        btc=archive(int(year),'BTC','klines').open
        for r in g.itertuples():
            t=pd.Timestamp(r.date)
            def at(m):
                return btc.at[t+pd.Timedelta(minutes=m)]
            if at(15)!=r.btc15 or int(r.side*(at(4320)-r.threshold)<=0)!=r.failed72:
                raise ValueError(r.date)
            phase=int(np.sign(at(-1440)-at(-21*1440)))
            p=btc.loc[t:].iloc[1:145].to_numpy()
            for m in (30,60,240,720):
                yield r,phase,m,p[:m//5]

def main():
    rows=[]
    for r,phase,m,p in paths():
        back=np.flatnonzero(r.side*(p-r.threshold)<=0)
        rows.append(dict(date=r.date,year=r.date[:4],minute=m,side=r.side,phase=phase,
                         down=r.down,state=state(r.side,r.threshold,p),
                         first_back=5*(int(back[0])+1) if len(back) else None,
                         support_reclaim=int(r.side==-1 and any(p>r.threshold)),
                         failed72=r.failed72,reason=r.reason))
    a=pd.DataFrame(rows)
    a.to_csv('paths.csv',index=False)
    for name,keys in [('states',['year','minute','state']),('phases',['year','phase','down']),
                      ('direction',['year','minute','side','state'])]:
        b=a[a.minute==240] if name=='phases' else a
        b.groupby(keys).failed72.agg(['size','sum','mean']).to_csv(name+'.csv')

if __name__=='__main__':
    main()
