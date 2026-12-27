"""RE121–130: historical replay only. Run in research/re121130."""
import sys
import pandas as pd
import numpy as np
sys.path.insert(0,'../re111120')
import run111 as prev
s,p,r = prev.s,prev.p,prev.r

CONTROLS = ['RE81','hold','RE88','RE102','RE103']
NEW = ['RE'+str(i) for i in range(121,128)]
SAVERS = ['RE103','RE121','hold','RE81']


def decide(previous,target,weights):
    return previous is None or previous!=target or max(abs(np.asarray(weights)-target/3))>=.05-1e-12


def exposure(breadth,trend):
    return 50*np.asarray(breadth)*np.asarray(trend)


def average(sample):
    corr = np.corrcoef(sample,rowvar=False)
    if not np.isfinite(corr).all():
        raise ValueError('incomplete correlation')
    return corr[np.triu_indices(3,1)].mean()


def index(values,deposits):
    return 1000*np.cumprod(values/(np.r_[1000.,values[:-1]]+deposits))


def signals(c,dates,btc,b):
    _,levels = s.schedules(c.SPY,dates,b)
    starts = list(levels)
    m = c.index.get_indexer(dates[starts])-1
    breadth = s.paths(c.SPY,m,b.reindex(c.index[m]).tolist())[1]
    trend = r.flags(btc).loc[dates[starts]].to_numpy()
    coin = exposure(breadth,trend)
    ret = c[['SPY','QQQ','GLD']].pct_change().values
    result = {}
    for j,(t,q) in enumerate(levels.items()):
        x = ret[m[j]-251:m[j]+1]
        if len(x)!=252:
            raise ValueError('prehistory')
        result[t] = (q,breadth[j],trend[j],coin[j],average(x[-63:]),average(x))
    return result


def instructions(model,row):
    q,breadth,trend,coin,short,long = row
    if model in ('RE81','hold'):
        return 1.,0.
    if model in ('RE88','RE124'):
        return 1.,None
    if model=='RE123':
        return q,None
    if model in ('RE102','RE122'):
        return breadth,50*breadth
    if model=='RE125':
        return breadth,coin
    if model=='RE126':
        return max(.25,q-.25*(short>long)),50*trend
    if model in ('RE103','RE121','RE127'):
        return q,50*trend
    raise ValueError(model)


def inputs(c,o,rate,btc,b,dates):
    calendar = btc.loc[dates[0]:dates[-1]].index
    lookup = dates.get_indexer(calendar)
    return (dates,lookup,o.loc[dates,['SPY','QQQ','GLD']].values,
            c.loc[dates,['SPY','QQQ','GLD']].values,rate.loc[dates].values,
            rate.reindex(calendar,method='ffill').values,btc.loc[calendar].values,
            signals(c,dates,btc,b))


def simulate(data,model,cost,lag,saving=False):
    dates,lookup,op,close,rf,daily,prices,plan = data
    fee,fixed = s.FEES[cost]
    cf = .001 if cost=='base' else .002
    wallet = 0. if model in ('RE81','hold') else 50.
    cash = 1000.-wallet
    shares = np.zeros(3)
    coin = fees = moved = 0.
    deposits = np.zeros(len(dates))
    units = np.empty(len(dates))
    previous = None
    hw = 1000.
    due = resume = -1
    exits = trades = 0
    q,bt = 0.,0.
    etf = cash
    orders = {}
    events = []
    for j,i in enumerate(lookup):
        if j:
            wallet += p.old.interest(wallet,daily[j],1)
            coin *= prices[j]/prices[j-1]
        if i>=0:
            day = dates[i]
            if i:
                cash += p.old.interest(cash,rf[i],(day-dates[i-1]).days)
            if i in plan:
                goal,bgoal = instructions(model,plan[i])
                year = i==0 or dates[i-1].year!=day.year
                if model in ('RE121','RE122'):
                    reb = decide(previous,goal,shares*close[i-1]/etf if i else np.zeros(3))
                else:
                    reb = (i==0 or (model!='hold' and (year or previous!=goal)))
                previous = goal
                dep = 100. if saving and i else 0.
                deposits[i] = dep
                cash += dep
                orders[i+lag-1] = goal,bgoal,reb,dep,year
            execute = i in orders
            reb = False
            dep = 0.
            if execute:
                q,bt,reb,dep,year = orders[i]
                if model=='RE124' and year and i>=lag:
                    moved += wallet
                    events.append((day.date(),'transfer',wallet))
                    cash += wallet
                    wallet = 0.
            if i==due:
                exits += 1
                resume = i+21
                events.append((day.date(),'exit',float(shares@op[i]+cash+coin+wallet)))
            paused = i<resume
            if paused:
                reb = execute = i==due
            if i==resume:
                resume = due = -1
                reb = execute = True
                events.append((day.date(),'return',float(shares@op[i]+cash+wallet)))
            if reb or dep:
                # On a savings-only date split just the contribution, without selling.
                target = np.full(3,0. if paused else q/3)
                current = shares*op[i]
                v,free = (current,cash) if reb else (np.zeros(3),dep)
                post = p.solve(v,free,target,fee,fixed)
                charge = free+v.sum()-post
                delta = post*target-v
                fees += charge
                trades += np.count_nonzero(abs(delta)>1e-8)
                shares += delta/op[i]
                cash -= delta.sum()+charge
                if paused:
                    shares[:] = 0.
                if cash < -1e-6 or shares.min() < -1e-8:
                    raise ValueError('leverage')
            if (i==0 and model in ('RE88','RE123','RE124')) or (execute and bt is not None):
                desired = 0. if paused else (50. if model in ('RE88','RE123','RE124') else bt)
                coin,wallet,f = s.trade(coin,wallet,desired,cf)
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
            if model=='RE127' and due<0:
                if events and events[-1][:2]==(day.date(),'return'):
                    hw = total
                hw = max(hw,total)
                if total<=.90*hw:
                    due = i+lag
                    events.append((day.date(),'signal',total))
    tw = index(units,deposits)
    return pd.Series(tw,index=dates),units[-1],fees,trades,exits,moved,events,deposits


def run():
    c,o,rate,btc,b,fx = prev.inputs()
    old = pd.read_csv('../re111120/scores.csv').set_index(['era','model','cost','lag'])
    passive = pd.read_csv('../re8190/results.csv').query("model=='hold' and mode=='raw'").set_index(['era','model','cost','lag'])
    rows,flows,stress,events,history = [],[],[],[],[]
    rng = np.random.default_rng(111120)
    for era,(start,end) in s.ERAS.items():
        dates = c.loc[start:end].index
        data = inputs(c,o,rate,btc,b,dates)
        ix = prev.blocks(len(dates),rng)
        for i,row in data[-1].items():
            history.append((era,dates[i].date(),*row))
        for cost in ('base','stress'):
            for lag in (1,2):
                for model in CONTROLS+NEW:
                    eq,last,fees,n,exits,moved,log,dep = simulate(data,model,cost,lag)
                    key = (era,model,cost,lag)
                    metrics = p.metric(eq)
                    if model in CONTROLS:
                        reference = (passive if model=='hold' else old).loc[key]
                        np.testing.assert_allclose([*metrics,fees],reference['net cagr dd calmar vol no5 fees'.split()].astype(float),atol=1e-5,rtol=0)
                    rows.append((*key,*metrics,fees,n,exits,moved))
                    events.extend((*key,*a) for a in log)
                    if cost=='base' and lag==1:
                        stress.append((era,model,*prev.stress(eq,ix)))
                for model in SAVERS:
                    eq,last,fees,n,_,_,_,dep = simulate(data,model,cost,lag,True)
                    paid = 1000+dep.sum()
                    flows.append((era,model,cost,lag,paid,last,last-paid,*p.metric(eq)[1:3],fees,n))
    df = pd.DataFrame(rows,columns='era model cost lag net cagr dd calmar vol no5 fees orders exits transferred'.split())
    df['passes'] = (df.cagr>=12)&(df.dd<15)&(df.no5>0)
    rank = df.groupby('model').agg(min_calmar=('calmar','min'),min_cagr=('cagr','min'),max_dd=('dd','max'),
        min_no5=('no5','min'),passes=('passes','sum'),cases=('net','size')).sort_values('min_calmar',ascending=False).reset_index()
    if not rank.cases.eq(8).all() or len(rank)!=12 or len(flows)!=32:
        raise ValueError('missing scenarios')
    for name,tab in [('scores',df),('rank',rank),('savings',pd.DataFrame(flows,columns='era model cost lag paid final profit tw_cagr tw_dd fees orders'.split())),
            ('events',pd.DataFrame(events,columns='era model cost lag date action usd'.split())),
            ('signals',pd.DataFrame(history,columns='era first_open risk breadth trend btc125 corr63 corr252'.split())),
            ('bootstrap',pd.DataFrame(stress,columns='era model p05_return median_return p95_dd pct_loss pct_dd_ge15'.split()))]:
        if tab.isna().any().any():
            raise ValueError(name)
        tab.to_csv(name+'.csv',index=False,float_format='%.7f')
    baseline = pd.read_csv('../re111120/rank.csv')
    combined = pd.concat([baseline[~baseline.model.isin(CONTROLS)],rank]).sort_values('min_calmar',ascending=False)
    assert len(combined)==41 and combined.model.is_unique
    combined.to_csv('combined.csv',index=False,float_format='%.7f')
    print(rank)


if __name__=='__main__':
    run()
