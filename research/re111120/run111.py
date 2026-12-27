"""RE111–120. Read-only market inputs and isolated historical accounts."""
import hashlib
import json
from pathlib import Path
import sys
import pandas as pd
import numpy as np

sys.path.insert(0,'../re101110')
import run101 as r
s,p = r.s,r.p
ASSETS = ['SPY','QQQ','GLD','ACWI','USMV','QUAL','SHY','DBC']
ROT = ['ACWI','GLD','DBC','SHY']
STYLES = {'RE112':'ACWI','RE113_USMV':'USMV','RE113_QUAL':'QUAL'}


def inputs():
    c,o,rate,_ = p.load()
    px = r.sources()['coinbase']
    raw = pd.read_parquet('prices.parquet',columns=['ticker','date','open','close','adj_close'],
            filters=[('ticker','==','SHY'),('date','>=',pd.Timestamp('2013-01-01')),
                     ('date','<=',pd.Timestamp(r.END))]).set_index('date')
    c['SHY'] = raw.adj_close
    o['SHY'] = raw.adj_close*raw.open/raw.close
    for name in ('ACWI','USMV','QUAL','DBC'):
        f = name+'.json'
        r.obtain(f,'https://query2.finance.yahoo.com/v8/finance/chart/'+name+
                 '?period1=1356998400&period2=1796083200&interval=1d')
        a = json.loads(Path(f).read_text())['chart']['result'][0]
        if a['meta']['currency']!='USD' or a['meta']['symbol']!=name:
            raise ValueError(f)
        z = a['indicators']
        q = pd.DataFrame(z['quote'][0],index=pd.to_datetime(a['timestamp'],unit='s').normalize())
        q['adjusted'] = z['adjclose'][0]['adjclose']
        c[name] = q.adjusted
        o[name] = q.adjusted*q.open/q.close
    for v in (c,o):
        if not (v.loc['2014':]>0).all().all():
            raise ValueError('incomplete market')
    r.obtain('fx.csv','https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXUSEU')
    fx = pd.read_csv('fx.csv',index_col=0,parse_dates=True).DEXUSEU.dropna()
    fx = fx.reindex(c.index,method='ffill',tolerance=pd.Timedelta(days=7))
    if not fx.gt(0).all():
        raise ValueError('FX coverage')
    b = pd.read_csv('../re5665/breadth.csv',index_col=0,parse_dates=True).breadth
    digest = hashlib.sha256(pd.concat([c,o,fx],axis=1).loc['2014':].to_csv(float_format='%.6f').encode()).hexdigest()
    if digest!='2d62420d56315bb377d8e049f06b5e64c9abb750251f527d163537332eedd8d7':
        raise ValueError('input revised')
    return c,o,rate,px,b,fx


def configs():
    specs = json.loads(Path('candidates.json').read_text())
    if len(specs)!=2 or {x['id'] for x in specs}!={'RE102','RE103'} or len({x['ledger'] for x in specs})!=2:
        raise ValueError('ledger collision')
    for x in specs:
        if x['enabled'] is not False or x['mode']!='offline_replay' or (x['start_usd'],x['etf_usd'],x['btc_usd'])!=(1000,950,50):
            raise ValueError('offline only')
        if (x['etf_rule'],x['btc_rule'])!=dict(RE102=('RE94','breadth'),RE103=('RE85','prior_sma200'))[x['id']]:
            raise ValueError('rule changed')
    return {x['id']:x for x in specs}


def target(model,q,bread,trend):
    if model not in ('RE102','RE103'):
        raise ValueError(model)
    stock,coin = (bread,bread) if model=='RE102' else (q,trend)
    return [950*stock/3]*3+[50*coin]


def style(ticker):
    return {ticker:2/3,'GLD':1/3}


def reserve(q):
    return {'SPY':q/3,'QQQ':q/3,'GLD':q/3,'SHY':1-q}


def top(sample):
    if len(sample)!=253 or not (sample>0).all().all():
        raise ValueError('momentum history')
    momentum = sample.iloc[-1]/sample.iloc[0]-1
    return sorted(momentum.index,key=lambda k:(-momentum[k],k))[:2]


def weights(d):
    w = np.array([d.get(a,0.) for a in ASSETS])
    if w.min()<0 or abs(w.sum()-1)>1e-10:
        raise ValueError('weights')
    return w


def build(c,dates,levels):
    schedules = {k:{} for k in [*STYLES,'RE114','RE115','RE116','monthly','RE118']}
    ledger = []
    previous = previous_q = None
    for i,q in levels.items():
        t = c.index.get_loc(dates[i])-1
        if t<252:
            raise ValueError('warmup')
        year = i==0 or dates[i].year!=dates[i-1].year
        if year:
            for k,v in STYLES.items():
                schedules[k][i] = weights(style(v))
            schedules['RE116'][i] = weights(dict(SPY=1/3,QQQ=1/3,DBC=1/3))
        if year or q!=previous_q:
            schedules['RE114'][i] = weights(reserve(q))
        previous_q = q
        pair = top(c[ROT].iloc[t-252:t+1])
        change = year or set(pair)!=previous
        if change:
            schedules['RE115'][i] = weights({k:.5 for k in pair})
        previous = set(pair)
        ledger.append((c.index[t].date(),dates[i].date(),*pair,change))
        for model in ['monthly','RE118']:
            schedules[model][i] = weights(dict(SPY=1/3,QQQ=1/3,GLD=1/3))
    return schedules,ledger


def rebalance(d,plan,cost,lag,band=False):
    dates,opening,close,rf = d
    shares = np.zeros(len(ASSETS))
    cash = 1000.
    fees = 0.
    eq = []
    for i,day in enumerate(dates):
        if i:
            cash += p.old.interest(cash,rf[i],(day-dates[i-1]).days)
        key = i-lag+1
        if key in plan:
            w = plan[key]
            # Test only the previous month-end close, even for delayed fills.
            if not band or not key or abs(shares*close[key-1]/eq[key-1]-w).max()>=.05:
                v = shares*opening[i]
                after = p.solve(v,cash,w,*s.FEES[cost])
                fees += cash+v.sum()-after
                cash = 0.
                shares = after*w/opening[i]
        value = shares*close[i]
        wealth = cash+value.sum()
        if i==len(dates)-1:
            f,k = s.FEES[cost]
            exit_cost = value.sum()*f+k*np.count_nonzero(value)
            wealth -= exit_cost
            fees += exit_cost
        eq.append(wealth)
    return pd.Series(eq,index=dates),fees


def previous(c,o,rate,dates,plans,cost,lag):
    d = s.arrays(c[p.NAMES],o[p.NAMES],rate,dates)
    for symbol in p.old.ASSETS[:2]:
        x = p.old.inputs(c[symbol],o[symbol],rate,lag).loc[dates]
        for k,m,paid in [('RE76','mix',False),('RE77','mix',True),('RE78','phase',True)]:
            v = p.old.portfolio(x,m,1000,s.FEES[cost],paid)
            yield k+'_'+symbol,v[0],v[2]
    for m in ['hold','phase']:
        v = p.old.combine([p.old.portfolio(p.old.inputs(c[a],o[a],rate,lag).loc[dates],
                           m,1000/3,s.FEES[cost],True) for a in p.old.ASSETS])
        yield 'hold' if m=='hold' else 'RE79',v[0],v[2]
    for k in ['RE82','RE83','RE84','RE86','RE87']:
        v = p.simulate(d,plans[k,'raw'],cost,lag)
        yield k,v[0],v[1]


def crypto(d,rate,px,bread,levels,orders,lag,cost,specs):
    dates = d[0]
    prices = px.loc[dates[0]:dates[-1]]
    rates = rate.reindex(prices.index,method='ffill').values
    keys = list(levels)
    trend = r.flags(px).loc[dates[keys]].tolist()
    for model in ['RE88','cash','static','RE95',*specs]:
        spec = specs.get(model,{})
        eq,f,_ = s.replay(d,orders,spec.get('etf_rule','RE81' if model=='RE88' else 'RE85'),
                          cost,lag,spec.get('etf_usd',950))
        daily = eq.reindex(prices.index,method='ffill').values
        fee = .001 if cost=='base' else .002
        if model=='RE88':
            pair,bf,_ = p.bitcoin(prices,rates,fee,daily,True)
            yield model,eq+pair.btc.loc[dates],f+bf
            continue
        targets = {}
        for j,i in enumerate(keys):
            if model in specs:
                q = target(model,levels[i],bread[j],trend[j])[3]/spec['btc_usd']
            else:
                q = 1. if model=='static' else levels[i]
            if model!='cash':
                targets[dates[i+lag-1]] = q
        v,bf,_ = r.invest(prices,rates,daily,targets,fee,1.)
        yield model,v.loc[dates].set_axis(dates),f+bf


def blocks(n,rng):
    if n<21:
        raise ValueError('insufficient data')
    return (rng.integers(0,n-20,size=(10000,12,1))+np.arange(21)).reshape(10000,252)


def stress(eq,ix):
    values = np.r_[1000.,eq]
    growth = values[1:]/values[:-1]
    result = []
    for chunk in np.array_split(ix,10):
        cur = np.cumprod(growth[chunk],axis=1)
        high = np.maximum(1.,np.maximum.accumulate(cur,axis=1))
        result.append(np.column_stack([cur[:,-1]-1,(1-cur/high).max(axis=1)]))
    ret,dd = np.vstack(result).T
    return 100*np.array([np.quantile(ret,.05),np.median(ret),np.quantile(dd,.95),np.mean(ret<0),np.mean(dd>=.15)])


def run():
    c,o,rate,px,b,fx = inputs()
    specs = configs()
    rng = np.random.default_rng(111120)
    scores,mc,rotation,ledgers = [],[],[],[]
    for era,(start,end) in s.ERAS.items():
        dates = c.loc[start:end].index
        ix = blocks(len(dates),rng)
        orders,levels = s.schedules(c.SPY,dates,b)
        m = c.index.get_indexer(dates[list(levels)])-1
        _,bread = s.paths(c.SPY,m,b.reindex(c.index[m]).tolist())
        plans = p.plans(c[p.NAMES],dates)
        schedules,log = build(c,dates,levels)
        rotation.extend(log)
        d = s.arrays(c[p.NAMES],o[p.NAMES],rate,dates)
        new = s.arrays(c[ASSETS],o[ASSETS],rate,dates)
        conversion = fx.iloc[m[0]]/fx.loc[dates]
        for cost in ('base','stress'):
            for lag in (1,2):
                accounts = list(previous(c,o,rate,dates,plans,cost,lag))
                accounts.extend((k,*s.replay(d,orders,k,cost,lag)[:2]) for k in s.MAIN)
                accounts.extend(crypto(d,rate,px,bread,levels,orders,lag,cost,specs))
                accounts.extend((k,*rebalance(new,v,cost,lag,k=='RE118')) for k,v in schedules.items())
                for k,eq,fees in accounts:
                    if not eq.index.equals(dates) or not eq.gt(0).all():
                        raise ValueError(k)
                    usd = p.metric(eq)
                    eur = p.metric(eq*conversion)
                    scores.append((era,k,cost,lag,*usd,fees,eur[0],eur[1],eur[2],eur[0]-usd[0]))
                    if lag==1 and cost=='base':
                        mc.append((era,k,*stress(eq,ix)))
                        if k in specs:
                            for i in [*levels][1:]+[len(dates)]:
                                ledgers.append((specs[k]['ledger'],era,dates[i-1].date(),eq.iloc[i-1]))
    df = pd.DataFrame(scores,columns='era model cost lag net cagr dd calmar vol no5 fees eur_net eur_cagr eur_dd fx_effect'.split())
    df['passes'] = (df.cagr>=12)&(df.dd<15)&(df.no5>0)
    rank = df.groupby('model').agg(min_calmar=('calmar','min'),min_cagr=('cagr','min'),max_dd=('dd','max'),
        min_no5=('no5','min'),passes=('passes','sum'),cases=('net','size')).sort_values('min_calmar',ascending=False).reset_index()
    if not rank.cases.eq(8).all() or len(rank)!=34 or df.isna().any().any():
        raise ValueError(rank.shape)
    for name,tab in [('scores',df),('rank',rank),('rotation',pd.DataFrame(rotation,columns='signal first_open first second rebalance'.split())),
            ('bootstrap',pd.DataFrame(mc,columns='era model p05_return median_return p95_dd pct_loss pct_dd_ge15'.split()))]:
        tab.to_csv(name+'.csv',index=False,float_format='%.7f')
    for key,tab in pd.DataFrame(ledgers,columns='ledger era month_end usd'.split()).groupby('ledger'):
        tab.to_csv(key+'.csv',index=False,float_format='%.6f')
    print(rank.head(10))


if __name__=='__main__':
    run()
