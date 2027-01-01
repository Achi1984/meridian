"""Offline replay of a complete QT560 export through an explicit UTC cutoff."""
from review import read,path,pd
import sys
import numpy as np

def replay(history,new,year,cut):
    cut=pd.Timestamp(cut)
    if cut.tzinfo or cut.year!=year or new.empty or cut.month>11:
        raise ValueError('UTC cutoff or empty window')
    a=new.copy()
    if (a.duplicated(['symbol','start','cost']).any() or not a.symbol.isin(['ALGO','DOT']).all()
        or not a.start.dt.year.eq(year).all() or not a.start.dt.month.le(11).all()
        or not (a.start+pd.Timedelta('120min')<=cut).all() or a.warm.dtype!='bool'
        or not a.cost.isin([1,2]).all() or not a.part.between(0,1).all()
        or not np.isfinite(a[['vol','direct','partial','adaptive']]).all().all() or (a.vol<0).any()
        or not np.allclose(a.adaptive,np.where(a.vol>=5,a.direct,a.partial),rtol=1e-8,atol=1e-8)
        or ((a.part==0)&(a.partial!=0)).any() or (a.adaptive.abs()>=1000).any()):
        raise ValueError('invalid forward input')
    pairs=a.groupby(['symbol','start'])
    if not pairs.size().eq(2).all() or pairs[['part','warm','vol']].nunique().gt(1).any().any():
        raise ValueError('unpaired')
    a['maker']=a.adaptive
    a['limit']=1.
    a.loc[(a.vol<5)&(a.part==0),'limit']=float('nan')
    allrows=pd.concat([history[history.year<year],a],ignore_index=True)
    for k in (1,2):
        for market in ('ALGO','DOT','mix'):
            g=allrows[(allrows.cost==k)&allrows.warm]
            if market!='mix':
                g=g[g.symbol==market]
            for r in path(g,2 if market=='mix' else 1):
                if r['start'].year==year:
                    yield dict(cost=k,symbol=market,**r)

if __name__=='__main__':
    new=pd.read_csv(sys.argv[1],parse_dates=['start'])
    print(pd.DataFrame(replay(read(),new,2027,sys.argv[2])).to_csv(index=False))
