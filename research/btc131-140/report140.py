import pandas as pd
import numpy as np


def stats(rs):
    x=np.array(rs)*.01
    path=np.cumprod(np.r_[1,1+x])
    return dict(n=len(x),wins=sum(x>0),pct=100*(path[-1]-1),
                dd=100*max(1-path/np.maximum.accumulate(path)),
                no_best=100*(np.prod(1+np.sort(x)[:-1])-1) if len(x)>1 else None)

if __name__=='__main__':
    a=pd.read_csv('events.csv')
    rows=[]
    for year,x in a.groupby(a.time.str[:4]):
        for s in (0,-1,1):
            for f in (0,1):
                g=x[(x.side!=0)&(x.passed>=f)]
                if s:
                    g=g[g.side==s]
                for bp in (11,22):
                    rows.append(dict(year=year,side=s,filtered=f,bp=bp,**stats(g['r'+str(bp)])))
    pd.DataFrame(rows).to_csv('results.csv',index=False,float_format='%.10g')
