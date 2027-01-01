"""Diagnostic only. Run after sha256sum -c inputs.sha256."""
import json
from pathlib import Path
import pandas as pd
import numpy as np


def revisions(a,b):
    x,y = dict(a['curve']),dict(b['curve'])
    if len(x)!=len(a['curve']) or len(y)!=len(b['curve']):
        raise ValueError('duplicate curve date')
    return [(a['asOf'],b['asOf'],k,x[k],y[k],round((y[k]-x[k])*10000,4),
             k==a['asOf'][:10]) for k in sorted(x.keys() & y.keys()) if x[k]!=y[k]]


def algo(legs,exits):
    d=legs[legs.strategy=='ALGO-120']
    en=d[d.leg=='entry'].set_index('start',verify_integrity=True)
    ex=d[d.leg=='exit'].set_index('start',verify_integrity=True)
    e=exits[exits.strategy_id=='algo-120/V12.61'].set_index('exit_ms',verify_integrity=True)
    if not (len(en)==len(ex)==len(e)==9 and set(ex.index)==set(en.index)
            and set(ex.model)==set(e.index) and en.side.eq(1).all() and ex.side.eq(-1).all()):
        raise ValueError('unmatched ALGO trades')
    out=[]
    for k,i in en.iterrows():
        j=ex.loc[k]
        t=e.loc[j.model]
        cost=t.entry_fee+t.exit_fee
        np.testing.assert_allclose(t.gross-cost-t.funding_paid,t.net,atol=1e-9)
        np.testing.assert_allclose(1000*(j.reference/i.reference-1),t.gross,atol=1e-9)
        if not (i.model==k<i.receipt_or_log<j.model<j.receipt_or_log and
                0<i.minute_open and 0<j.minute_open):
            raise ValueError('missing quote or inconsistent order')
        out.append([int(k),i.delay_min,j.delay_min,t.net,t.net-cost,
                    1000*(j.minute_open/i.minute_open-1),t.gross])
    return pd.DataFrame(out,columns='entry_ms delay_in delay_out net double_cost proxy_gross model_gross'.split())


def annual(df):
    rows=[]
    for key,g in df.groupby(['era','cost','lag']):
        if not g.date.is_monotonic_increasing or g.date.duplicated().any():
            raise ValueError('order')
        prev={'RE81':1000.,'RE134':1000.}
        for year,h in g.groupby(g.date.dt.year):
            row=[*key,year,str(h.date.iloc[-1].date()),len(h)]
            for m in prev:
                path=np.r_[prev[m],h[m]]
                row.extend([100*(path[-1]/path[0]-1),100*(1-path/np.maximum.accumulate(path)).max()])
                prev[m]=path[-1]
            rows.append(row)
    return pd.DataFrame(rows,columns='era cost lag year end sessions ret81 dd81 ret134 dd134'.split())


if __name__=='__main__':
    a,b,c=[json.loads(Path(f+'.json').read_text()) for f in ['old','middle','now']]
    rev=pd.DataFrame(revisions(a,b)+revisions(b,c),columns='before after date old new delta_bp_initial current_day'.split())
    trades=algo(pd.read_csv('legs.csv'),pd.read_csv('exits.csv'))
    years=annual(pd.read_csv('daily.csv.gz',parse_dates=['date']))
    for name,data in [('mt',rev),('algo',trades),('re',years)]:
        data.to_csv(name+'.csv',index=False,float_format='%.9f')
    print(rev.to_string(index=False))
    for k in ['net','double_cost','proxy_gross','model_gross']:
        s=trades[k]
        print(k,s.sum(),s.nsmallest(6).sum(),(s>0).sum())
    print(years.query('cost=="base" and lag==1').round(2).to_string(index=False))
    y=years[years.year<2026]
    print(y.assign(win=y.ret134>y.ret81,safer=y.dd134<y.dd81).groupby('year')[['win','safer']].sum())
