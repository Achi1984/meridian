from data620 import pd,Path,sys,keys,collect
from decimal import Decimal as D, ROUND_FLOOR
import numpy as np
sys.path.insert(0,str(Path('../qt581-600').resolve()))
from compare600 import account

def order(s,p):
    tick={'DOT':'.001','ADA':'.0001','ALGO':'.00001','XRP':'.0001','XLM':'.00001'}[s]
    return (D(str(p))*D('.9998')).quantize(D(tick),rounding=ROUND_FLOOR)

def fractions(d):
    files=collect(keys())
    out=[]
    for (s,day),z in d.groupby(['symbol',d.start.dt.date]):
        p=files[f'{s}USDT-aggTrades-{day}.zip']
        if not p:
            raise ValueError(day)
        a=pd.read_csv(p,dtype={'price':str,'quantity':str})
        if a.agg_trade_id.duplicated().any() or not a.transact_time.is_monotonic_increasing or a.is_buyer_maker.dtype!='bool':
            raise ValueError(day)
        for r in z.itertuples():
            ms=r.start.value//10**6
            w=a[a.transact_time.between(ms,ms+59999)]
            if w.empty:
                raise ValueError(r.start)
            v=w[(w.transact_time>=ms+1000)&w.is_buyer_maker]
            limit=order(s,r.opening)
            usd=sum((D(x.price)*D(x.quantity) for x in v.itertuples() if D(x.price)<limit),D(0))
            out.append(dict(symbol=s,start=r.start,part=min(1.,float(usd)/1000)))
    return pd.DataFrame(out)

def build():
    def read(name):
        return pd.read_csv(name,parse_dates=['start'])
    events=read('../btc241-250/events.csv')
    old=read('../qt541-560/full.csv')
    extra=read('../qt521-540/routes.csv').query("symbol=='XRP'")
    panel=read('../btc191-200/panel.csv').query("symbol in ['ADA','XLM']")
    fresh=fractions(events.query("symbol in ['ADA','XLM']"))
    fresh=panel.merge(fresh,on=['symbol','start'],validate='many_to_one')
    a=pd.concat([old,extra,fresh],ignore_index=True)
    ix=['symbol','start','cost']
    d=events.merge(a[ix+['vol','part','adaptive','maker']],on=ix[:2],how='outer',validate='one_to_many')
    if len(d)!=1796 or d.duplicated(ix).any() or not d.part.between(0,1).all() or d.vol.isna().any():
        raise ValueError('schedule')
    fast=d.vol>=5
    lim=np.array([float(order(r.symbol,r.opening)) for r in d.itertuples()])
    entry=np.where(fast,d.opening,lim)
    d['share']=np.where(fast,1.,d.part)
    d['limit']=np.where(d.share>0,1.,np.nan)
    def value(p,f):
        return d.share*1000*((p-f)/entry-1-d.cost*(np.where(fast,7,2)+7*p/entry)/10000)
    d['base']=value(d.end,d.full_paid)
    d['stop']=value(d.early,d.paid)
    known=d.adaptive.notna()
    if known.sum()!=1596 or not np.allclose(d.base[known],d.adaptive[known],atol=1e-6,rtol=0):
        raise ValueError('historical drift')
    passive=(~known)&(~fast)
    if not np.allclose(d.base[passive],(d.part*d.maker)[passive],atol=1e-6,rtol=0):
        raise ValueError('maker drift')
    return d[d.warm].sort_values(['start','symbol'])

def select(d,arm):
    if arm=='skip':
        d=d[~d.failed]
    return d.assign(maker=d.stop if arm=='stop' else d.base)

def report(d):
    rows=[]
    risk=[]
    for k,g in d.groupby('cost'):
        for arm in ['base','skip','stop']:
            for s,z in g.groupby('symbol'):
                years=sorted(z.start.dt.year.unique())
                for y in ([0]+years if len(years)>1 else years):
                    b=z[z.start.dt.year==y] if y else z
                    x=select(b,arm)
                    rows.append(dict(cost=k,symbol=s,year=y,arm=arm,n=len(x),fills=x.limit.count(),
                        net=x.maker.sum(),delta=x.maker.sum()-b.base.sum(),
                        ex3=x.maker.sum()-x.maker.clip(lower=0).nlargest(3).sum()))
            for s in ['ALGO','DOT','mix']:
                x=select(g[g.symbol.isin(['ALGO','DOT'] if s=='mix' else [s])],arm)
                risk.append(dict(cost=k,symbol=s,arm=arm,**account(x,2 if s=='mix' else 1)))
    pd.DataFrame(rows).to_csv('years.csv',index=False,float_format='%.10g')
    pd.DataFrame(risk).to_csv('risk.csv',index=False,float_format='%.10g')
    d[['symbol','start','cost','vol','failed','atr','minutes','share','base','stop']].to_csv('ledger.csv',index=False,float_format='%.10g')
if __name__=='__main__':
    report(build())
