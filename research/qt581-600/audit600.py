from data600 import files,top,pd
from decimal import Decimal as D, ROUND_FLOOR
from math import isclose

def limit(s,p):
    return float((D(str(p))*D('.9998')).quantize(D('.00001' if s=='ALGO' else '.001'),rounding=ROUND_FLOOR))

def fill(rows,target,quote):
    units=usd=0.
    for p,q in rows:
        take=min(q,(target-usd)/p if quote else target-units)
        units+=take
        usd+=take*p
        if (usd if quote else units)>=target-1e-10:
            break
    return units,usd

def check(t,direct,entry,target,archives,lim=None,ref=None):
    side=1 if entry and direct else -1
    def file(kind):
        return archives[f'ALGOUSDT-{kind}-{t.date()}.zip']
    a=pd.read_csv(file('aggTrades'))
    if a.agg_trade_id.duplicated().any() or not a.transact_time.is_monotonic_increasing or a.is_buyer_maker.dtype!='bool':
        raise ValueError('bad tape')
    ms=t.value//10**6
    u=a[a.transact_time.between(ms+1000,ms+59999)&(a.is_buyer_maker==(side==-1))]
    if not direct:
        u=u[u.price<lim]
    rows=list(u[['price','quantity']].itertuples(index=False,name=None))
    quote=entry and direct
    qty,usd=fill(rows,target,quote)
    if ref:
        rq,rv=ref(rows,float(target),quote)
        if not isclose(qty,rq) or not isclose(usd,rv):
            raise ValueError('reference')
    if not isclose(usd if quote else qty,target):
        raise ValueError('insufficient volume')
    depth=age=None
    if file('bookDepth'):
        d=pd.read_csv(file('bookDepth'),parse_dates=['timestamp'])
        d=d[(d.percentage==side)&(d.timestamp<t)].sort_values('timestamp')
        if len(d):
            age=(t-d.timestamp.iloc[-1]).total_seconds()
            depth=d.notional.iloc[-1]
    return dict(qty=qty,price=usd/qty if direct else lim,volume=(u.price*u.quantity).sum(),
                seconds=(u.transact_time.iloc[len_used(rows,target,quote)-1]-ms)/1000,depth=depth,age=age)

def len_used(rows,target,quote):
    total=0.
    for i,(p,q) in enumerate(rows,1):
        total+=p*q if quote else q
        if total>=target-1e-10:
            return i
    raise ValueError('coverage')

def run(ref=None):
    archives=files()
    events=pd.read_csv('../btc231-240/events.csv',parse_dates=['start'])
    out=[]
    for r in top().merge(events,on=['symbol','start','warm'],validate='one_to_one').itertuples():
        direct=r.vol>=5
        lim=limit('ALGO',r.opening)
        x=check(r.start,direct,True,1000 if direct else 1000/lim,archives,lim,ref)
        y=check(r.start+pd.Timedelta('120min'),True,False,x['qty'],archives,ref=ref)
        gross=x['qty']*(y['price']-x['price']-r.full_paid)
        fees=(.7 if direct else .2)+.0007*x['qty']*y['price']
        out.append(dict(start=r.start,direct=direct,model=r.adaptive,replay=gross-fees,
            stress=gross-2*fees,minutes=r.minutes,**{'in_'+k:v for k,v in x.items()},
            **{'out_'+k:v for k,v in y.items()}))
    if len(out)!=3:
        raise ValueError('selection')
    return pd.DataFrame(out)

if __name__=='__main__':
    run().to_csv('fills.csv',index=False,float_format='%.12g')
