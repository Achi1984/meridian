from decimal import Decimal as D, ROUND_FLOOR
import pandas as pd
from inputs import collect,key,days

def sales(rows,start,limit):
    return sum((D(px)*D(q) for t,px,q,sell in rows
                if start+1000<=t<start+60000 and sell and D(px)<D(limit)),D(0))

def run(ref=None):
    files=collect(key(d) for d in days)
    depth=pd.read_csv('../qt161-180/depth.csv',parse_dates=['at'])
    depth=depth[(depth.side=='buy')&(depth.delay_min==1)].set_index('at')
    a=pd.read_csv('../btc171-180/signals.csv',parse_dates=['start'])
    a=a[(a.state==1)&(a.start.dt.year==2026)]
    if len(a)!=124 or depth.index.has_duplicates:
        raise ValueError('calendar')
    out=[]
    for day,g in a.groupby(a.start.dt.strftime('%Y-%m-%d')):
        f=files[key(day).split('/')[-1]]
        if f:
            trades=pd.read_csv(f,dtype={'price':str,'quantity':str})
            if (not trades.transact_time.is_monotonic_increasing or trades.agg_trade_id.duplicated().any()
                or trades.is_buyer_maker.dtype!='bool'):
                raise ValueError(day)
        for r in g.itertuples():
            t=r.start.value//10**6
            limit=str((D(str(r.opening))*D('.9998')).quantize(D('.00001'),rounding=ROUND_FLOOR))
            info=depth.loc[r.start]
            valid=bool(pd.notna(info.snapshot) and pd.Timestamp(info.snapshot)<r.start
                       and info.inverted==False and info.minus_1>=1000)
            amount=qual=None
            if f:
                u=trades[trades.transact_time.between(t,t+59999)]
                rows=list(u[['transact_time','price','quantity','is_buyer_maker']].itertuples(index=False,name=None))
                amount=sales(rows,t,limit)
                if ref and ref(rows,t,limit)!=amount:
                    raise ValueError('reference mismatch')
                qual=int(amount>=1000)
                if qual and pd.isna(r.limit):
                    raise ValueError('candle mismatch')
            out.append(dict(start=r.start,cost=r.cost,limit=limit,depth=valid,sales_usdt=amount,
                crossed=int(pd.notna(r.limit)),qualified=qual,maker=r.maker,direct=r.taker,
                strict=None if qual is None else qual*r.maker))
    d=pd.DataFrame(out)
    results=[]
    for k,g in d.groupby('cost'):
        z=g.dropna(subset=['qualified'])
        miss=z[z.qualified==0].direct
        results.append(dict(cost=k,known=len(z),depth=g.depth.sum(),crossed=z.crossed.sum(),
          qualified=z.qualified.sum(),both=z[z.depth].qualified.sum(),maker=z.maker.sum(),
          strict=z.strict.sum(),direct=z.direct.sum(),missed=miss.clip(lower=0).sum(),
          avoided=-miss.clip(upper=0).sum(),no_sep=z[z.start.dt.month!=9].strict.sum()))
    if not ref:
        d.to_csv('fills.csv',index=False)
        pd.DataFrame(results).to_csv('evidence.csv',index=False,float_format='%.10g')

if __name__=='__main__':
    run()
