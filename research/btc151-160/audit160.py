"""Concentration and Kelly shadow using only earlier completed modeled fills."""
import pandas as pd
from algo160 import speed
from lead import quarter


def shadow(z,col):
    nav=1000.
    past=[]
    used=0
    for r in z.itertuples():
        v=[x for end,x in past if end<r.start]
        w=quarter(v)*len(v)/(len(v)+30) if len(v)>=30 else 0
        if col=='maker' and not r.filled:
            continue
        pnl=getattr(r,col)/1000
        nav+=min(nav,1000)*w*pnl
        used+=int(w>0)
        past.append((getattr(r,col+'_exit'),pnl))
    return nav,used


if __name__=='__main__':
    a=pd.read_csv('ledger.csv',parse_dates=['start','taker_exit','maker_exit'])
    rows=[]
    for (early,scale),g in a.groupby(['early','scale']):
        for regime,z in [('all',g),('btc_up',g[g.state==1])]:
            for col in ('maker','taker'):
                nav,n=shadow(z,col)
                month=z.groupby(z.start.dt.month)[col].sum()
                rows.append(dict(early=early,scale=scale,regime=regime,mode=col,
                  total=z[col].sum(),best_month=month.idxmax(),best=month.max(),
                  ex_month=z[col].sum()-month.max(),ex_top3=z[col].sum()-z[col].nlargest(3).sum(),
                  used=n,kelly_end=nav))
    pd.DataFrame(rows).to_csv('audit.csv',index=False,float_format='%.10g')
