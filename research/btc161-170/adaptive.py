"""BTC161-170. Research only. Run from this directory."""
from decimal import Decimal
from statistics import median
from math import isfinite
import sys,os
from pathlib import Path
import pandas as pd

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'btc151-160'))
from algo160 import load,minutes,net,passive
minute=pd.Timedelta(minutes=1)

def catchup(opening,close,volume,previous):
    if (len(previous)!=60 or not all(map(isfinite,[opening,close,volume,*previous]))
        or min(opening,close)<=0 or min(volume,*previous)<0):
        raise ValueError('bad inputs')
    o,c=map(lambda x: Decimal(str(x)), (opening,close))
    return o<c<=o*Decimal('1.0007') and volume>0 and volume>=median(previous)

def run(ref=None):
    signals,p,f,bars=load()
    here=Path.cwd()
    try:
        os.chdir(root/'qt161-180')
        c=pd.concat(pd.read_csv(x,usecols=['open_time','close']) for x,_ in minutes.files()[:11])
        if not pd.to_datetime(c.open_time,unit='ms').reset_index(drop=True).equals(pd.Series(p.index)):
            raise ValueError('clock')
        c.index=p.index
    finally:
        os.chdir(here)
    rows=[]
    for r in signals.itertuples():
        t=r.time+minute
        b=bars.loc[t]
        o=p.at[t]
        close=c.at[t,'close']
        if not b.low<=close<=b.high:
            raise ValueError(t)
        prev=list(bars.volume.loc[t-60*minute:t-minute])
        args=o,close,b.volume,prev
        ok=catchup(*args)
        if ref and ok!=ref(*args):
            raise ValueError(t)
        limit=passive(1,o,b.low,b.high,.00001)
        late=t+2*minute
        for mode in ('taker','maker','always','adaptive'):
            price,at,fee,kind=o,t,7,'direct'
            if mode!='taker':
                if limit:
                    price,fee,kind=limit,2,'limit'
                elif mode=='always' or (mode=='adaptive' and ok):
                    price,at,kind=p.at[late],late,'catch'
                else:
                    price,kind=None,'skip'
            for h in (120,240):
                end=t+h*minute
                if min(bars.at[x,'volume'] for x in (t,at,end))<=0:
                    raise ValueError(t)
                paid=1000*(f.at[end]-f.at[at])/price if price else 0
                for cost in (1,2):
                    value=net(1,price,p.at[end],1000,paid,fee*cost,7*cost) if price else 0
                    rows.append(dict(start=t,state=r.state,mode=mode,kind=kind,h=h,cost=cost,
                        change_bp=(close/o-1)*10000,volume=b.volume,median60=median(prev),
                        fill=at if price else None,price=price,paid=paid,end=end,exit=p.at[end],
                        entry_bp=(price/o-1)*10000 if price else None,pnl=value))
    d=pd.DataFrame(rows)
    totals=[]
    for (mode,h,cost),g in d.groupby(['mode','h','cost']):
        for state,z in [('all',g),('up',g[g.state==1]),('down',g[g.state==-1])]:
            catch=z[z.kind=='catch']
            totals.append(dict(mode=mode,h=h,cost=cost,state=state,n=len(z),taken=z.price.count(),
                catches=len(catch),above7=(catch.entry_bp>7+1e-8).sum(),extra=catch.pnl.sum(),
                net=z.pnl.sum(),ex_sep=z[z.start.dt.month!=9].pnl.sum(),
                ex_best=z.pnl.sum()-max(0,z.pnl.max())))
    if not ref:
        m=d.query("mode=='always' and kind=='catch' and cost==1 and h==120").copy()
        m['immediate']=d.query("mode=='taker' and cost==1 and h==120").set_index('start').pnl.reindex(m.start).values
        m.to_csv('misses.csv',index=False,float_format='%.12g')
        d.to_csv('events.csv',index=False,float_format='%.12g')
        pd.DataFrame(totals).to_csv('summary.csv',index=False,float_format='%.9g')

if __name__=='__main__':
    run()
