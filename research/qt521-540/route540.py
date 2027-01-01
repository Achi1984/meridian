"""Frozen execution experiment, linear partial fills at 1000 USDT."""
from inputs540 import keys,collect,Path,sys,pd
from math import fsum,isfinite
from decimal import Decimal as D, ROUND_FLOOR
sys.path[:0]=[str(Path('../'+x).resolve()) for x in ('qt461-480','qt481-500')]
from evidence import sales
from portfolio500 import simulate

def share(rows):
    if len(rows)!=15 or any(not isfinite(v) or not isfinite(b) or not 0<=b<=v for v,b in rows):
        raise ValueError('volume')
    total=fsum(v for v,b in rows)
    if total==0:
        raise ValueError('empty')
    return fsum(b for v,b in rows)/total

def route(vol,usd,maker,direct):
    if not all(map(isfinite,(vol,usd,maker,direct))) or min(vol,usd)<0:
        raise ValueError('input')
    return direct if vol>=5 else min(1.,usd/1000)*maker

def prepare(ref=None,buy=None):
    files=collect(keys())
    a=pd.read_csv('../btc191-200/panel.csv',parse_dates=['start'])
    a=a[a.symbol.isin(['ALGO','DOT','XRP'])].copy()
    oi=pd.read_csv('../qt501-520/observations.csv',parse_dates=['start'])
    a=a.merge(oi[['start','symbol','oi']],on=['start','symbol'],validate='many_to_one')
    x=pd.read_csv('../btc201-210/prices.csv',parse_dates=['start'])
    old=pd.read_csv('../qt481-500/partials.csv',parse_dates=['start'])
    a=a.merge(x.drop(columns='maker'),on=['start','symbol','cost'],how='left',validate='one_to_one')
    a=a.merge(old[['start','cost','direct','usd']].assign(symbol='ALGO'),on=['start','cost','symbol'],how='left',validate='one_to_one')
    if len(a)!=724 or a.oi.isna().any():
        raise ValueError('coverage')
    out=[]
    for s,g in a.groupby('symbol'):
        bars=pd.concat(pd.read_csv(p,usecols=['open_time','volume','taker_buy_volume']) for n,p in files.items() if n.startswith(s+'USDT-1m-'))
        bars.index=pd.to_datetime(bars.open_time,unit='ms')
        if bars.index.has_duplicates:
            raise ValueError('clock')
        for d,z in g.groupby(g.start.dt.strftime('%Y-%m-%d')):
            if s!='ALGO':
                tape=pd.read_csv(files[f'{s}USDT-aggTrades-{d}.zip'],dtype={'price':str,'quantity':str})
                if not tape.transact_time.is_monotonic_increasing or tape.agg_trade_id.duplicated().any() or tape.is_buyer_maker.dtype!='bool':
                    raise ValueError(d)
            for t,h in z.groupby('start'):
                ix=pd.date_range(end=t-pd.Timedelta('2min'),periods=15,freq='min')
                rows=list(bars.loc[ix,['volume','taker_buy_volume']].itertuples(index=False,name=None))
                b=share(rows)
                if buy and abs(buy(rows)-b)>1e-10:
                    raise ValueError('share')
                if s!='ALGO':
                    tick=D('.001' if s=='DOT' else '.0001')
                    lim=(D(str(h.opening.iloc[0]))*D('.9998')).quantize(tick,rounding=ROUND_FLOOR)
                    ms=t.value//1000000
                    u=tape[tape.transact_time.between(ms,ms+59999)]
                    v=float(sales(u[['transact_time','price','quantity','is_buyer_maker']].itertuples(index=False,name=None),ms,str(lim)))
                    if v and not h.limit.eq(float(lim)).all():
                        raise ValueError('limit')
                for r in h.itertuples():
                    usd,direct=(r.usd,r.direct) if s=='ALGO' else (v,r.taker)
                    args=(r.vol,usd,r.maker,direct)
                    pnl=route(*args)
                    if ref and abs(ref(*args)-pnl)>1e-8:
                        raise ValueError('route')
                    out.append(dict(symbol=s,start=t,cost=r.cost,vol=r.vol,oi=r.oi,buy=b,
                        part=min(1.,usd/1000),partial=min(1.,usd/1000)*r.maker,
                        direct=direct,adaptive=pnl))
    return pd.DataFrame(out)

def run(ref=None,buy=None):
    a=prepare(ref,buy)
    if ref or buy:
        return
    stats=[]
    for (s,y,k),g in a.groupby(['symbol',a.start.dt.year,'cost']):
        strong=(g.oi>0)&(g.buy>.5)
        for label,z in [('all',g),('both',g[strong]),('other',g[~strong]),('high',g[g.vol>=5])]:
            stats.append(dict(symbol=s,year=y,cost=k,arm=label,n=len(z),full=(z.part==1).sum(),
                partials=((z.part>0)&(z.part<1)).sum(),direct=z.direct.sum(),partial=z.partial.sum(),
                adaptive=z.adaptive.sum(),ex3=z.adaptive.sum()-z.adaptive.clip(lower=0).nlargest(3).sum()))
    totals=[]
    trace=[]
    for k,g in a[a.start.dt.year==2026].groupby('cost'):
        for mode in ('direct','partial','adaptive'):
            d=g.copy()
            d['maker']=d[mode]
            d['limit']=1.
            if mode!='direct':
                d.loc[(d.part==0)&((mode=='partial')|(d.vol<5)),'limit']=float('nan')
            x,h=simulate(d)
            trace.append(h.assign(cost=k,mode=mode))
            totals.append(dict(cost=k,mode=mode,n=len(d),fills=x.filled.sum(),
               concurrent=(h.peak_reserved>1).sum(),weighted=((h.fills>0)&(h.weight>0)).sum(),
               kelly=h.kelly.iloc[-1],fixed=h.fixed.iloc[-1],dd_pct=h.dd_pct.iloc[-1]))
    for name,d in [('routes',a),('summary',stats),('accounts',totals),('trace',pd.concat(trace))]:
        pd.DataFrame(d).to_csv(name+'.csv',index=False,float_format='%.10g')

if __name__=='__main__':
    run()
