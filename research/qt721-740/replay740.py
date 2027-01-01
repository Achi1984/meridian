"""Resized historical orders, using only the original execution windows."""
from prepare740 import data,archives,trades,pd,collect,extract
from replay680 import ticks,take,marks
from decimal import Decimal as D, ROUND_FLOOR,ROUND_CEILING
from path720 import drawdown
import numpy as np

def budget(sigma):
    if not np.isfinite(sigma) or sigma<=0:
        raise ValueError('volatility')
    return .25*min(1.,.02/sigma)

def checked(frame,target,quote,ref):
    a=take(frame,target,quote)
    if ref:
        b=ref(list(frame[['price','qty']].itertuples(index=False,name=None)),target,quote)
        if not np.allclose(a,b,rtol=1e-10,atol=1e-8):
            raise ValueError('fill reference')
    return a

def execute(r,target,a,b,ref=None):
    long=r.side==1
    if r.fast:
        q,v=checked(a[a.sell!=long],target,True,ref)
    else:
        raw=D(str(r.opening))*(D(1)-r.side*D('.0002'))
        p=float(raw.quantize(D(1).scaleb(-ticks[r.symbol]),rounding=ROUND_FLOOR if long else ROUND_CEILING))
        z=a[(a.sell==long)&((a.price-p)*r.side<0)]
        v=min(target,(z.price*z.qty).sum())
        q=v/p
    if not q:
        return 0.,0.,0.,0.
    sold,value=checked(b[b.sell==long],q,False,ref)
    if abs(sold-q)>1e-7:
        raise ValueError(('incomplete exit',r.start,target))
    fee=(v*(7 if r.fast else 2)+value*7)/10000
    return v,v/q,r.side*(value-v-r.paid*q),fee

def minute(r,files):
    ix=pd.date_range(r.start,periods=121,freq='min')
    names={f'{r.symbol}USDT-1m-{t:%Y-%m}.zip' for t in (ix[0],ix[-1])}
    a=pd.concat([marks(files[n]) for n in sorted(names)]).loc[ix]
    p=a[['high','low'] if r.side==1 else ['low','high']].to_numpy()
    return p,r.side*r.paid*(ix>=r.fund_at)

def path(r,window,v,price,net,k):
    marks,fund=window
    ratio=marks/price
    delta=r.side*(ratio-1)-fund[:,None]/price-k*(7 if r.fast else 2)/10000
    return np.append(v*delta.ravel(),net),max(.005*ratio[:,1]-delta[:,1])

def run(ref=None):
    d=data().merge(pd.read_csv('../btc301-310/trend.csv',parse_dates=['start']),on=['start','symbol'],validate='one_to_one')
    if len(d)!=126:
        raise ValueError('calendar')
    files=collect(archives(d))
    raw=pd.read_csv('windows.csv.gz',parse_dates=['slot'],float_precision='round_trip')
    tape=dict(tuple(raw.groupby(['symbol','slot'],sort=False)))
    orig=trades().set_index('start')
    curve=pd.read_csv('../qt681-700/curve.csv',parse_dates=['start']).set_index(['cost','start'])
    audit=[]
    market={}
    empty=raw.iloc[:0]
    for r in d.itertuples():
        t=r.start
        a=tape.get((r.symbol,t),empty)
        b=tape.get((r.symbol,t+pd.Timedelta('120min')),empty)
        v,p,g,f=execute(r,1000,a,b,ref)
        if (v>0)!=(t in orig.index) or (v and abs(g-f-orig.at[t,'net'])>1e-7):
            raise ValueError(('baseline',t))
        if v:
            market[t]=(r,a,b,minute(r,files))
        audit.append(dict(symbol=r.symbol,start=t,phase=r.phase,accelerating=r.accelerating,
                          entry=v,net=g-f,stress=g-2*f))
    pd.DataFrame(audit).to_csv('audit.csv',index=False,float_format='%.12g')
    allrows=[]
    for cost,k in [('net',1),('stress',2)]:
        for policy in ['kelly','vol','fixed']:
            for lev in [1,3,5,10]:
                nav=peak=1000.
                for t,(r,a,b,window) in market.items():
                    c=curve.loc[(cost,t)]
                    if c.history<30:
                        continue
                    w=dict(kelly=c.weight,vol=budget(r.sigma),fixed=.25)[policy]
                    target=min(nav,1000)*w*lev/2
                    v,p,g,f=execute(r,target,a,b,ref)
                    if v<=0:
                        raise ValueError(('zero',t,w))
                    pnl=g-k*f
                    x,m=path(r,window,v,p,pnl,k)
                    if m>=1/lev:
                        raise ValueError(('margin',t,lev))
                    values=nav+x
                    dd=drawdown(np.r_[peak,values])
                    peak=max(peak,values.max())
                    nav+=pnl
                    allrows.append(dict(cost=cost,policy=policy,lev=lev,start=t,symbol=r.symbol,target=target,
                        filled=v,pnl=pnl,nav=nav,dd=dd,buffer=v*(1/lev-m)))
    z=pd.DataFrame(allrows)
    z.to_csv('execution.csv',index=False,float_format='%.10g')
    summary=[]
    for (cost,policy,lev),g in z.groupby(['cost','policy','lev']):
        for label,h in [('history',g[g.start.dt.year<2026]),('discovery',g[g.start.dt.year==2026]),('combined',g)]:
            summary.append(dict(cost=cost,policy=policy,lev=lev,period=label,n=len(h),
                partial=sum(h.filled<h.target-1e-7),target=h.target.sum(),filled=h.filled.sum(),
                net=h.pnl.sum(),dd=h.dd.max() if label!='discovery' else None,min_buffer=h.buffer.min()))
    pd.DataFrame(summary).to_csv('results.csv',index=False,float_format='%.12g')

if __name__=='__main__':
    extract()
    run()
