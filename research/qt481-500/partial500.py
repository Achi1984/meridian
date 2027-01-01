"""Recompute QT480 sales and linear partial fills on the full BTC-up calendar."""
from input500 import get,Path,pd,sys
sys.path.insert(0,str(Path('../qt461-480').resolve()))
from evidence import sales,D

def fraction(usd):
    if not usd.is_finite() or usd<0:
        raise ValueError('volume')
    return float(min(D(1),usd/D(1000)))

def run(ref=None):
    files=get()
    a=pd.read_csv('../btc171-180/signals.csv',parse_dates=['start'])
    a=a[a.state==1]
    out=[]
    for day,g in a.groupby(a.start.dt.strftime('%Y-%m-%d')):
        f=files['ALGOUSDT-aggTrades-'+day+'.zip']
        if f:
            trades=pd.read_csv(f,dtype={'price':str,'quantity':str})
            if (not trades.transact_time.is_monotonic_increasing or trades.agg_trade_id.duplicated().any()
                or trades.is_buyer_maker.dtype!='bool'):
                raise ValueError(day)
        for t,z in g.groupby('start'):
            ms=t.value//1000000
            limit=(D(str(z.opening.iloc[0]))*D('.9998')).quantize(D('.00001'),rounding='ROUND_FLOOR')
            amount=None
            if f:
                u=trades[trades.transact_time.between(ms,ms+59999)]
                rows=u[['transact_time','price','quantity','is_buyer_maker']].itertuples(index=False,name=None)
                amount=sales(rows,ms,limit)
                if amount and z.limit.isna().any():
                    raise ValueError(t)
            for r in z.itertuples():
                part=fraction(amount) if amount is not None else None
                pnl=r.maker*part if part is not None else None
                if ref and part is not None and abs(ref(float(amount),r.maker)-pnl)>1e-8:
                    raise ValueError('partial mismatch')
                out.append(dict(start=t,cost=r.cost,usd=amount,part=part,partial=pnl,full=r.maker,
                    strict=None if part is None else r.maker*int(part==1),direct=r.taker))
    d=pd.DataFrame(out)
    totals=[]
    for (y,k),g in d.groupby([d.start.dt.year,'cost']):
        z=g.dropna()
        totals.append(dict(year=y,cost=k,n=len(g),known=len(z),full_count=(z.part==1).sum(),
           partial_count=((z.part>0)&(z.part<1)).sum(),direct=z.direct.sum(),maker=z.full.sum(),
           strict=z.strict.sum(),partial=z.partial.sum(),ex3=z.partial.sum()-z.partial.nlargest(3).sum()))
    if not ref:
        d.to_csv('partials.csv',index=False,float_format='%.12g')
        pd.DataFrame(totals).to_csv('years.csv',index=False,float_format='%.10g')

if __name__=='__main__':
    run()
