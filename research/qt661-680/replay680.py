from data680 import orders,keys,collect,pd,Path,sys
from decimal import Decimal as D, ROUND_FLOOR,ROUND_CEILING
import zipfile
import numpy as np
from functools import lru_cache
sys.path.insert(0,str(Path('../qt641-660').resolve()))
from tape660 import take

ticks=dict(ALGO=5,ADA=4,XLM=5,XRP=4,SOL=2,AVAX=3,DOT=3,NEAR=3,LINK=3)

def read(f,cols,names):
    with zipfile.ZipFile(f) as z, z.open(z.namelist()[0]) as raw:
        header=None if raw.read(1).isdigit() else 0
    a=pd.read_csv(f,usecols=cols,header=header)
    a.columns=names.split()
    if not a.ms.is_monotonic_increasing:
        raise ValueError(f)
    return a.set_index('ms')

def windows(d,files):
    for s,g in d.groupby('symbol'):
        slots=set(g.start)|set(g.start+pd.Timedelta('120min'))
        for day in sorted({t.date() for t in slots}):
            f=files[f'{s}USDT-aggTrades-{day}.zip']
            a=read(f,[0,1,2,5,6],'id price qty ms sell')
            if a.id.duplicated().any() or a.sell.dtype!='bool' or not (a[['price','qty']]>0).all().all():
                raise ValueError(f)
            for t in slots:
                if t.date()==day:
                    ms=t.value//10**6
                    yield (s,t),a.loc[ms+1000:ms+299999].copy()

def fill(r,a,b,extended=None):
    long=r.side==1
    fast=r.vol>=5
    if fast:
        q,v=take(a[a.sell!=long],1000,True)
    else:
        price=D(str(r.opening))*(D(1)-r.side*D('.0002'))
        p=float(price.quantize(D(1).scaleb(-ticks[r.symbol]),rounding=ROUND_FLOOR if long else ROUND_CEILING))
        z=a[(a.sell==long)&((a.price-p)*r.side<0)]
        v=min(1000.,(z.price*z.qty).sum())
        q=v/p
    sold,value=take(b[b.sell==long],q,False) if q else (0.,0.)
    fraction=sold/q if q else 1.
    if abs(sold-q)>1e-7:
        if extended is None:
            raise ValueError('incomplete')
        sold,value=take(extended[extended.sell==long],q,False)
        if abs(sold-q)>1e-7:
            return dict(entry=v,price=v/q,fee=None,net=None,stress=None,exit_share=fraction,late=None)

    fee=(v*(7 if fast else 2)+value*7)/10000
    gross=r.side*(value-v-r.paid*q)
    ok=fraction>=1-1e-10
    return dict(entry=v,price=v/q if q else None,fee=fee if ok else None,net=gross-fee if ok else None,
                stress=gross-2*fee if ok else None,exit_share=fraction,late=None if ok else gross-fee)

@lru_cache(4)
def marks(path):
    a=read(path,[0,2,3],'ms high low')
    a.index=pd.to_datetime(a.index,unit='ms')
    if a.index.has_duplicates or not ((a.high>=a.low)&(a.low>0)).all():
        raise ValueError(path)
    return a

def margin(r,p,files,ref):
    ix=pd.date_range(r.start,periods=121,freq='min')
    names={f'{r.symbol}USDT-1m-'+(str(t.date()) if t.strftime('%Y-%m')=='2026-12' else t.strftime('%Y-%m'))+'.zip' for t in (ix[0],ix[-1])}
    a=pd.concat([marks(files[n]) for n in sorted(names)]).loc[ix]
    adverse=(a.low if r.side==1 else a.high).to_numpy()
    ratio=adverse/p
    cost=(7 if r.vol>=5 else 2)/10000+r.side*r.paid/p*(ix>=r.fund_at)
    loss=.005*ratio+cost-r.side*(ratio-1)
    for lev in (3,5,10):
        if ref and any(ref(r.side,p,m,lev,c)!=(u>=1/lev) for m,c,u in zip(adverse,cost,loss)):
            raise ValueError('margin mismatch')
    return max(loss)

def run(ref=None):
    d=orders()
    files=collect(keys(d))
    tape=dict(windows(d,files))
    rows=[]
    for r in d.itertuples():
        t=r.start
        s=r.symbol
        u=t+pd.Timedelta('120min')
        a,b=tape[s,t],tape[s,u]
        f=fill(r,a.loc[:t.value//10**6+59999],b.loc[:u.value//10**6+59999],b)
        risk=margin(r,f['price'],files,ref) if f['entry'] else None
        rows.append(dict(symbol=s,start=t,side=r.side,**f,required=risk))
    a=pd.DataFrame(rows)
    old=a[(a.start.dt.month!=12)&(a.symbol=='ALGO')&(a.side==1)]
    prev=pd.read_csv('../qt641-660/algo.csv',parse_dates=['start'])
    pd.testing.assert_series_equal(old.set_index('start').net.sort_index(),prev.set_index('start').replay.sort_index(),
        check_names=False,atol=1e-7,rtol=0.)
    a.to_csv('ledger.csv',index=False,float_format='%.14g')
    print(len(a),sum(a.entry>0),a.required.max())

if __name__=='__main__':
    run()
