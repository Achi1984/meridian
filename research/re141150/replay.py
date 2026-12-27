"""Research only. Run from research/re141150 on the frozen RE140 cache."""
import sys
import json
from pathlib import Path
import pandas as pd
import numpy as np
sys.path.insert(0,'../re131140')
import engine as base
from run import crisis
old = base.old
s,p = base.s,base.p
CONTROLS = ['RE81','hold','RE103','RE124','RE126','RE134']
NEW = ['RE141','RE142','RE143','RE144','RE146','RE147']
MODELS = CONTROLS+NEW+['no_interest']
SAVERS = ['RE134','RE126','RE103','RE81','hold']
KEY = 'era model cost lag'
FIELDS = 'net cagr dd calmar vol no5 fees orders transferred'
ASSETS = ['SPY','QQQ','GLD','SHY']


def matched(q,filtered):
    loss = np.asarray(q)-np.asarray(filtered)
    return np.maximum(.25,q-np.r_[0.,np.cumsum(loss)[:-1]/np.arange(1,len(q))])


def scale(q,returns):
    if len(returns)!=63 or not np.isfinite(returns).all():
        raise ValueError('volatility window')
    vol = np.std(returns,ddof=1)*np.sqrt(252)
    return q if vol<=.10 else q*.10/vol


def weights(q,model):
    w = np.array([q/3,q/3,q/3,0.])
    if model=='RE142':
        w[3] = 1-q
    if model=='RE143':
        w[2] += (1-q)/2
    return w


def income(cash,rate,days,model):
    if model=='RE141':
        return max(0.,cash)*max(0.,rate)*days/36500
    return 0. if model=='no_interest' else p.old.interest(cash,rate,days)


def targets(c,dates,btc,b):
    plan = old.signals(c,dates,btc,b)
    q = np.array([row[0] for row in plan.values()])
    filtered = [base.instructions('RE126',row)[0] for row in plan.values()]
    control = matched(q,filtered)
    ret = c[ASSETS[:3]].pct_change().mean(axis=1)
    result = {}
    for j,(t,row) in enumerate(plan.items()):
        stop = c.index.get_loc(dates[t])
        volq = scale(q[j],ret.iloc[stop-63:stop].to_numpy())
        goals = {m:base.instructions(m,row) for m in CONTROLS}
        for m in ('RE141','RE142','RE143','no_interest'):
            goals[m] = goals['RE134']
        goals['RE144'] = control[j],50*row[2]
        goals['RE146'] = goals['RE134'][0],None
        goals['RE147'] = volq,50*row[2]
        result[dates[t]] = goals
    return result


def inputs(c,o,rate,btc,dates,plan):
    days = btc.loc[dates[0]:dates[-1]].index
    month = dates.to_period('M')
    first = np.flatnonzero(~month.duplicated())
    if not month[first].equals(pd.DatetimeIndex(plan.keys()).to_period('M')):
        raise ValueError('calendar')
    if any(dates[i]<day for i,day in zip(first,plan)):
        raise ValueError('premature execution')
    return (dates,dates.get_indexer(days),o.loc[dates,ASSETS].values,c.loc[dates,ASSETS].values,
            rate.loc[dates].values,rate.reindex(days,method='ffill').values,btc.loc[days].values,
            dict(zip(first,plan.values())))


def simulate(data,model,cost,lag,saving=False):
    dates,lookup,op,close,rf,daily,prices,plan = data
    fee,fixed = s.FEES[cost]
    cf = .001 if cost=='base' else .002
    wallet = 0. if model in ('RE81','hold') else 50.
    cash = 1000.-wallet
    shares = np.zeros(4)
    coin = fees = moved = interest = 0.
    trades = 0
    units = np.empty(len(dates))
    deposits = np.zeros(len(dates))
    previous = None
    orders = {}
    etf = cash
    for j,i in enumerate(lookup):
        if j:
            wallet += p.old.interest(wallet,daily[j],1)
            coin *= prices[j]/prices[j-1]
        if i>=0:
            day = dates[i]
            if i:
                credit = income(cash,rf[i],(day-dates[i-1]).days,model)
                cash += credit
                interest += credit
            if i in plan:
                q,bt = plan[i][model]
                year = i==0 or dates[i-1].year!=day.year
                reb = i==0 or (model!='hold' and (year or previous!=q))
                previous = q
                dep = 100. if saving and i else 0.
                deposits[i] = dep
                cash += dep
                orders[i+lag-1] = q,bt,reb,dep,year
            if i in orders:
                q,bt,reb,dep,year = orders[i]
                if model in ('RE124','RE146') and year and i>=lag:
                    moved += wallet
                    cash += wallet
                    wallet = 0.
                if reb or dep:
                    v,free = (shares*op[i],cash) if reb else (np.zeros(4),dep)
                    w = weights(q,model)
                    post = base.solve(v,free,w,fee,fixed)
                    charge = free+v.sum()-post
                    delta = post*w-v
                    fees += charge
                    trades += np.count_nonzero(abs(delta)>1e-8)
                    shares += delta/op[i]
                    cash -= delta.sum()+charge
                    if cash < -1e-6 or shares.min() < -1e-8:
                        raise ValueError('leverage')
                if bt is not None:
                    coin,wallet,f = s.trade(coin,wallet,bt,cf)
                    fees += f
            if i==0 and model in ('RE124','RE146'):
                coin,wallet,f = s.trade(coin,wallet,50.,cf)
                fees += f
            etf = cash+shares@close[i]
            if i==len(dates)-1:
                charge = fee*(shares@close[i])+fixed*(shares>1e-10).sum()
                trades += (shares>1e-10).sum()
                fees += charge
                etf -= charge
        excess = (coin-.05*(coin+wallet+etf))/(1-.05*cf)
        cap = min(50.,coin-max(0.,excess))
        coin,wallet,f = s.trade(coin,wallet,0. if j==len(lookup)-1 else cap,cf)
        fees += f
        total = etf+coin+wallet
        if coin>.05*total+1e-7 or total<=0:
            raise ValueError('invalid equity')
        if i>=0:
            units[i] = total
    eq = pd.Series(old.index(units,deposits),index=dates)
    return eq,units[-1],fees,trades,moved,interest,deposits


EU = {'SXR8.DE':'e02ef6755ffb171ee71fae69e683cfd3381dbc2d081df11bb1ec92f0abd43c98',
      'SXRV.DE':'1324eeafb9c11d32ae1c281522b68f7f148e3df9ab96737c2b933407df174a79',
      '4GLD.DE':'76172c937892cf6a99f0ed4b626e63c518ab94a4459f2d79e7a2d6498e981df1'}


def european(c,o,fx):
    import hashlib
    ec,eo = c.copy(),o.copy()
    for col,(ticker,digest) in zip(ASSETS,EU.items()):
        a = json.loads(Path(ticker+'.json').read_text())['chart']['result'][0]
        if a['meta']['currency']!='EUR' or a['meta']['symbol']!=ticker:
            raise ValueError(ticker)
        z = a['indicators']
        d = pd.DataFrame(z['quote'][0],index=pd.to_datetime(a['timestamp'],unit='s').normalize())
        d['adj'] = z['adjclose'][0]['adjclose']
        payload = d[['open','close','adj','volume']].to_csv(float_format='%.6f').encode()
        if hashlib.sha256(payload).hexdigest()!=digest or d.index.max()>pd.Timestamp(old.r.END):
            raise ValueError(ticker)
        # Drop empty exchange records from both sides of the paired study.
        d = d.loc[d.volume.gt(0)]
        ec[col] = d.adj*fx
        eo[col] = d.adj*d.open/d.close*fx.shift(1)
    return ec,eo


def run(out=Path('.')):
    if old.r.END!='2026-11-30' or any(end>old.r.END for _,end in s.ERAS.values()):
        raise ValueError('locked')
    for name in "ACWI.json DBC.json USMV.json QUAL.json btc.csv coinbase.csv fx.csv prices.parquet rates.csv yahoo.json".split():
        if not Path(name).is_file():
            raise FileNotFoundError(name)
    c,o,rate,btc,b,fx = old.prev.inputs()
    if max(c.index.max(),btc.index.max())>pd.Timestamp(old.r.END):
        raise ValueError('cutoff')
    ec,eo = european(c,o,fx)
    rng = np.random.default_rng(111120)
    scores,saving,windows,stress,eu,decisions = [],[],[],[],[],[]
    for era,(start,end) in s.ERAS.items():
        dates = c.loc[start:end].index
        plan = targets(c,dates,btc,b)
        data = inputs(c,o,rate,btc,dates,plan)
        common = dates[(ec.loc[dates,ASSETS].gt(0)&eo.loc[dates,ASSETS].gt(0)).all(axis=1)]
        paired = {k:inputs(x,y,rate,btc,common,plan) for k,x,y in [('US',c,o),('Xetra',ec,eo)]}
        ix = old.prev.blocks(len(dates),rng)
        for day,row in plan.items():
            decisions.append((era,day.date(),*[row[m][0] for m in MODELS]))
        for cost in ('base','stress'):
            for lag in (1,2):
                for m in MODELS:
                    key = (era,m,cost,lag)
                    eq,last,fees,n,moved,interest,_ = simulate(data,m,cost,lag)
                    scores.append((*key,*p.metric(eq),fees,n,moved,interest))
                    if era=='late':
                        for a,z in [('2020-01-01','2020-03-31'),('2022-01-01','2022-12-31')]:
                            windows.append((*key,a,z,*crisis(eq,a,z)))
                    if cost=='base' and lag==1:
                        stress.append((era,m,*old.prev.stress(eq,ix)))
                for m in SAVERS:
                    eq,last,fees,n,_,_,dep = simulate(data,m,cost,lag,True)
                    paid = 1000+dep.sum()
                    saving.append((era,m,cost,lag,paid,last,last-paid,*p.metric(eq)[1:3],fees,n))
                for market,series in paired.items():
                    eq,*_ = simulate(series,'RE134',cost,lag)
                    eur = eq*fx.shift(1).at[common[0]]/fx.loc[common]
                    eu.append((era,market,cost,lag,len(common),len(dates)-len(common),*p.metric(eur)[:3]))
    df = pd.DataFrame(scores,columns=(KEY+' '+FIELDS+' etf_interest').split())
    df['passes'] = (df.cagr>=12)&(df.dd<15)&(df.no5>0)
    rank = df[df.model!='no_interest'].groupby('model').agg(min_calmar=('calmar','min'),min_cagr=('cagr','min'),
        max_dd=('dd','max'),min_no5=('no5','min'),passes=('passes','sum'),cases=('net','size')).reset_index()
    prior = pd.read_csv('../re131140/combined.csv')
    combined = pd.concat([prior[~prior.model.isin(MODELS)],rank]).sort_values('min_calmar',ascending=False)
    ref = pd.read_csv('../re131140/scores.csv').set_index(KEY.split())
    actual = df[df.model.isin(CONTROLS)].set_index(KEY.split())[FIELDS.split()]
    np.testing.assert_allclose(actual,ref.loc[actual.index,actual.columns],rtol=0,atol=1e-5)
    tables = dict(scores=df,combined=combined,
        savings=pd.DataFrame(saving,columns=(KEY+' paid final profit tw_cagr tw_dd fees orders').split()),
        crisis=pd.DataFrame(windows,columns=(KEY+' start end return_pct dd').split()),
        europe=pd.DataFrame(eu,columns='era market cost lag sessions excluded net_eur cagr dd'.split()),
        targets=pd.DataFrame(decisions,columns=['era','first_open']+MODELS),
        bootstrap=pd.DataFrame(stress,columns='era model p05_return median_return p95_dd pct_loss pct_dd_ge15'.split()))
    if (len(combined)!=51 or not combined.model.is_unique or not combined.cases.eq(8).all()
        or len(actual)!=48 or len(saving)!=40 or len(windows)!=104 or len(eu)!=16 or df.duplicated(KEY.split()).any()):
        raise ValueError('coverage')
    for name,tab in tables.items():
        if tab.isna().any().any():
            raise ValueError(name)
        tab.to_csv(out/(name+'.csv'),index=False,float_format='%.7f')


if __name__=='__main__':
    run()
