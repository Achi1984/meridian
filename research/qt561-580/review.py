"""Frozen QT560 signals. Counterfactuals never feed the weights."""
import pandas as pd
import sys
from pathlib import Path
from math import isclose,fsum
sys.path.insert(0,str(Path('../qt481-500').resolve()))
from portfolio500 import cluster,weight

def read():
    d=pd.read_csv('../qt541-560/full.csv',parse_dates=['start'])
    c=pd.read_csv('../btc221-230/calendar.csv',parse_dates=['start'])
    a=d.merge(c,on=['symbol','start','warm'],how='outer',validate='many_to_one')
    if len(a)!=1534 or a.isna().any().any() or a.duplicated(['symbol','start','cost']).any():
        raise ValueError('calendar')
    a['year']=a.start.dt.year
    a['base']=True
    a['maker']=a.adaptive
    a['limit']=1.
    a.loc[(a.vol<5)&(a.part==0),'limit']=float('nan')
    return a.sort_values(['start','symbol'])

def november(a,ref=None):
    prices=pd.read_csv('../btc221-230/nov.csv',parse_dates=['start'])
    g=a[(a.symbol=='ALGO')&(a.year==2022)&(a.start.dt.month==11)].drop(columns='limit')
    z=g.merge(prices,on='start',validate='many_to_one')
    if len(z)!=len(g) or len(z)!=40:
        raise ValueError('coverage')
    rows=[]
    for r in z.itertuples():
        fast=r.vol>=5
        size=1000 if fast else 1000*r.part
        entry=r.opening if fast or not size else r.limit
        bp=(7 if fast else 2)*r.cost
        units=size/entry
        legs=(units*(r.exit_price-entry),-size*bp/10000,-units*r.exit_price*7*r.cost/10000,-units*r.paid)
        if ref:
            check=ref(entry,r.exit_price,size,r.paid,bp,7*r.cost)
            if len(check)!=4 or max(abs(v-w) for v,w in zip(check,legs))>1e-8:
                raise ValueError('agent')
        if not isclose(fsum(legs),r.adaptive,abs_tol=1e-7):
            raise ValueError(r.start)
        rows.append(dict(start=r.start,cost=r.cost,route='direct' if fast else 'passive',
            size=size,price=legs[0],entry_fee=legs[1],exit_fee=legs[2],funding=legs[3],net=r.adaptive))
    return pd.DataFrame(rows)

def path(g,n):
    hist=[]
    nav=fixed=peak=fp=1000.
    for _,x in pd.DataFrame(cluster(g)).groupby('group'):
        t=x.start.min()
        prev=[r for end,r in hist if end<t]
        w=weight(prev)
        rate=float(x.pnl.sum()/(1000*n))
        fills=x.filled.sum()
        if fills:
            hist.append((x.end.max(),rate))
        size=w*min(1000,nav)
        nav+=size*rate
        fixed+=.25*min(1000,fixed)*rate
        peak=max(peak,nav)
        fp=max(fp,fixed)
        yield dict(start=t,end=x.end.max(),prior=len(prev),fills=fills,weight=w,
                   k=nav-1000,f=fixed-1000,kdd=100*(1-nav/peak),fdd=100*(1-fixed/fp))

def report(a):
    rows=[]
    risk=[]
    old=pd.read_csv('../qt541-560/accounts.csv')
    for cost,b in a.groupby('cost'):
        for market in ('ALGO','DOT','mix'):
            d=b if market=='mix' else b[b.symbol==market]
            n=2 if market=='mix' else 1
            for arm in ('base','warm','lag'):
                g=d[d[arm]]
                h=pd.DataFrame(path(g,n))
                if arm!='lag':
                    r,=old[(old.year=='all')&(old.cost==cost)&(old.symbol==market)&(old.arm==arm)].itertuples()
                    if max(abs(h.k.iloc[-1]-r.kelly),abs(h.f.iloc[-1]-r.fixed))>1e-6:
                        raise ValueError('account drift')
                for y in [0,*range(2022,2027)]:
                    z=d if not y else d[d.year==y]
                    sel=z[z[arm]]
                    daily=sel.groupby(sel.start.dt.date).adaptive.sum()/n
                    net=daily.sum()
                    rows.append(dict(cost=cost,symbol=market,arm=arm,year=y,n=len(sel),net=net,
                        delta=net-z.adaptive.sum()/n,ex3=net-daily.clip(lower=0).nlargest(3).sum(),
                        without_year=(g.adaptive.sum()/n-net) if y else None))
                    x=h if not y else h[h.start.dt.year==y]
                    pre=h[h.start.dt.year<y]
                    rec=dict(cost=cost,symbol=market,arm=arm,year=y,groups=len(x),
                        deployed=((x.weight>0)&(x.fills>0)).sum())
                    for col in ('k','f'):
                        rec[col]=(x[col].iloc[-1]-(pre[col].iloc[-1] if len(pre) else 0)) if len(x) else 0
                        rec[col+'dd']=h[col+'dd'].max() if not y else None
                    risk.append(rec)
    return pd.DataFrame(rows),pd.DataFrame(risk)

if __name__=='__main__':
    a=read()
    november(a).to_csv('legs.csv',index=False,float_format='%.12g')
    for name,x in zip(['stability','capital'],report(a)):
        x.to_csv(name+'.csv',index=False,float_format='%.10g')
