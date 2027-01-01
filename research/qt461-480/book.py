import pandas as pd
import sys
from pathlib import Path
sys.path.insert(0,str(Path('../qt441-460').resolve()))
from capital import weight

def daily(d,h):
    same=(d.start+pd.Timedelta(minutes=h)).dt.normalize()==d.start.dt.normalize()
    z=d[same&d.filled].copy()
    return z.groupby(z.start.dt.normalize()).r.sum(),int((~same).sum())

def simulate(days):
    history=[]
    nav=peak=fixed=1000.
    dd=0.
    for t,r in days.items():
        w=weight(history)
        nav+=min(nav,1000)*w*r
        fixed+=min(fixed,1000)*.25*r
        peak=max(nav,peak)
        dd=max(dd,1-nav/peak)
        yield dict(day=t,r=r,n=len(history),w=w,kelly=nav,fixed=fixed,dd_pct=100*dd)
        history.append(r)

def run():
    a=pd.read_csv('fills.csv',parse_dates=['start'])
    b=pd.read_csv('../qt401-420/tape240.csv',parse_dates=['time'])
    report=[]
    trace=[]
    for k in (1,2):
        x=a[a.cost==k].copy()
        y=b[(b['mode']=='maker')&(b.bp==11*k)].copy()
        y['start']=y.time+pd.Timedelta('20min')
        y['r']=y.ret/3
        y['filled']=y.filled.astype(bool)
        btc,by=daily(y,240)
        for source in ('maker','strict'):
            if x[source].isna().any():
                continue
            x['r']=x[source]/1000
            x['filled']=x.crossed.eq(1) if source=='maker' else x.qualified.eq(1)
            algo,ax=daily(x,120)
            for name,d in [('algo',algo),('btc',btc),('mix',algo.add(btc,fill_value=0)/2)]:
                keys=dict(cost=k,source=source,book=name)
                rows=list(simulate(d.sort_index()))
                trace.extend(dict(**keys,**r) for r in rows)
                end=rows[-1]
                report.append(dict(**keys,excluded_algo=ax,excluded_btc=by,
                    shared=len(algo.index.intersection(btc.index)),days=len(rows),
                    used=sum(r['w']>0 for r in rows),kelly=end['kelly'],fixed=end['fixed'],dd_pct=end['dd_pct']))
    pd.DataFrame(report).to_csv('accounts.csv',index=False,float_format='%.10g')
    pd.DataFrame(trace).to_csv('daily.csv',index=False,float_format='%.10g')

if __name__=='__main__':
    run()
