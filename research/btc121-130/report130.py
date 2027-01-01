import pandas as pd
import numpy as np


def load():
    a=pd.read_csv('baskets.csv')
    if a.duplicated(['date','tag','lev','bp']).any() or not np.isfinite(a[['a','b','c']]).all().all() or a[['a','b','c']].min().min()< -1:
        raise ValueError('invalid rows')
    a['r']=a[['a','b','c']].mean(axis=1)
    a['year']=a.date.str[:4]
    return a


def metrics(rs,lev):
    x=np.array(rs)*.03/lev
    path=np.cumprod(np.r_[1,1+x])
    return dict(n=len(x),wins=sum(x>0),pct=100*(path[-1]-1),
                dd=100*max(1-path/np.maximum.accumulate(path)),
                no_best=100*(np.prod(1+np.sort(x)[:-1])-1) if len(x)>1 else None)


def run():
    rows=[]
    for (year,lev,bp),z in load().groupby(['year','lev','bp']):
        data=z.pivot(index='date',columns='tag',values='r')
        direction=z[z.tag=='counter'].set_index('date').side
        for tag in ('counter','bottom','hold','cut'):
            rs=data[tag]
            if tag=='cut':
                rs=rs.fillna(data.hold)
            for s in ([0,1,-1] if tag in ('counter','bottom') else [0]):
                v=rs.dropna()
                if s:
                    v=v[direction.reindex(v.index)==s]
                rows.append(dict(year=year,lev=lev,bp=bp,arm=tag,side=s,**metrics(v,lev)))
    pd.DataFrame(rows).to_csv('results.csv',index=False,float_format='%.10g')

if __name__=='__main__':
    run()
