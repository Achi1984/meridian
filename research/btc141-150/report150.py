import pandas as pd
import numpy as np
from horizon150 import H


def fixed(x):
    return 1000*np.prod(1+.01*np.asarray(x))


def run():
    rows=[]
    for h in H:
        a=pd.read_csv(f'h{h}.csv')
        if a.r22.min()<=-1:
            raise ValueError('review liquidation before attribution')
        for year,g in a.groupby(a.time.str[:4]):
            for tag,mask in [('all',g.side!=0),('down',g.down==1),('other',g.down==0),
                             ('favorable',g.favorable==1),('both',(g.favorable==1)&(g.down==1))]:
                z=g[mask]
                if z.empty:
                    rows.append(dict(h=h,year=year,group=tag,n=0))
                    continue
                funding=-3*z.side*z['carry']/z.opening
                rows.append(dict(h=h,year=year,group=tag,n=len(z),payments=z.payments.sum(),
                                 wins=(z.r11>0).sum(),base=fixed(z.r11),stress=fixed(z.r22),
                                 without_funding=fixed(z.r11-funding),
                                 funding_delta=fixed(z.r11)-fixed(z.r11-funding),
                                 no_best=fixed(sorted(z.r11)[:-1])))
    pd.DataFrame(rows).to_csv('summary.csv',index=False,float_format='%.12g')

if __name__=='__main__':
    run()
