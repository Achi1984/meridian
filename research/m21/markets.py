"""M21.11–50. Daily USD valuations, not execution prices. Protocol #2970."""
from pathlib import Path
from hashlib import file_digest
import sys
import numpy as np
import pandas as pd

ASSETS=('BTC','GLD','QQQ','SPY')
ERAS={'early':('2016-01-01','2019-12-31'),'late':('2020-01-01','2026-11-30')}
END='2026-11-30'


def data(root):
    for file,h in [('prices.parquet','d078a56d7b1c36ebe5119023adc65dbce778eabf29304529607d8be417e6b395'),
                   ('coinbase.csv','1db59e96aeacab5980353c235c3209605dc1e4404b236b3a4640d78302f726da')]:
        with (root/file).open('rb') as f:
            if file_digest(f,'sha256').hexdigest()!=h:
                raise ValueError(file)
    p=pd.read_parquet(root/'prices.parquet',columns=['ticker','date','adj_close'],
       filters=[('ticker','in',list(ASSETS[1:])),('date','>=',pd.Timestamp('2015-09-01')),
                ('date','<=',pd.Timestamp(END))]).pivot(index='date',columns='ticker',values='adj_close')
    p['BTC']=pd.read_csv(root/'coinbase.csv',parse_dates=[0],index_col=0).loc[:END,'CBBTCUSD']
    if p.index[p.isna().any(axis=1)].tolist()!=[pd.Timestamp('2020-09-04')]:
        raise ValueError('calendar')
    p=p.dropna()[list(ASSETS)].sort_index()
    if not np.isfinite(p.values).all() or p.min().min()<=0 or str(p.index[-1].date())!=END:
        raise ValueError('panel')
    return p


def signal(prices,i,lag,mult):
    if i<20+lag or lag not in (2,3) or mult not in (1,2):
        raise ValueError('warmup')
    p=prices[i-lag-20:i-lag+1]
    move=np.abs(p[1:]/p[:-1]-1).mean(axis=0)
    return move,move/(2*mult*np.array([.001,.0017,.0017,.0017]))


def fees(a,b,mult):
    d=np.abs(a-b)
    d[d<=1e-8]=0
    return mult*(d[0]*.001+d[1:].sum()*.0003+.35*np.count_nonzero(d[1:]))


def trade(before,cash,w,mult):
    total=before.sum()+cash
    equity=total
    for _ in range(32):
        equity=total-fees(before,equity*w,mult)
    after=equity*w
    cost=fees(before,after,mult)
    if equity<=0 or abs(after.sum()+cost-total)>1e-8:
        raise ValueError('budget')
    return after,cost


def dd(v):
    x=np.asarray(v)
    return 100*max(1-x/np.maximum.accumulate(x))


def interval(diff):
    rng=np.random.default_rng(2101)
    draws=rng.choice(diff,(10000,len(diff))).mean(axis=1)
    return np.quantile(draws,[.025,.975])*100


def simulate(p,era,lag,mult,tilt,check=None):
    prices=p.to_numpy()
    a,b=ERAS[era]
    dates=p.loc[a:b].index
    indices=p.index.get_indexer(dates)
    holdings=np.zeros(4)
    cash=1000.
    nav=[cash]
    months=[]
    costs=0.
    month=None
    for i,d in zip(indices,dates):
        before=holdings*prices[i]
        if month!=d.month:
            month=d.month
            move,score=signal(prices,i,lag,mult)
            leader=int(score.argmax())
            w=np.full(4,.2 if tilt else .25)
            if tilt:
                w[0 if tilt=='static' else leader]=.4
            after,cost=trade(before,cash,w,mult)
            if check:
                check(before,after,mult,cost,prices,i,lag,score)
            costs+=cost
            holdings=after/prices[i]
            cash=0.
            months.append(dict(date=d.date(),signal=p.index[i-lag].date(),leader=ASSETS[leader],
                               start=nav[-1],fee=cost,**dict(zip(ASSETS,score))))
        value=holdings@prices[i]
        if i==indices[-1]:
            liquidation=fees(holdings*prices[i],np.zeros(4),mult)
            if check:
                check(holdings*prices[i],np.zeros(4),mult,liquidation,None,None,None,None)
            costs+=liquidation
            value-=liquidation
            months[-1]['fee']+=liquidation
        nav.append(value)
        months[-1]['end']=value
    pnl=np.array([r['end']-r['start'] for r in months])
    ret=pnl/np.array([r['start'] for r in months])
    if abs(pnl.sum()+1000-nav[-1])>1e-7:
        raise ValueError('settlement')
    return dict(net=nav[-1]-1000,dd=dd(nav),cost=costs,
                ex5=pnl.sum()-sum(sorted(pnl[pnl>0],reverse=True)[:5])),months,ret


def run(root,out,check=None):
    p=data(root)
    scores,monthly,assets=[],[],[]
    for era,(a,b) in ERAS.items():
        frame=p.loc[a:b]
        block=frame.to_numpy()
        indices=p.index.get_indexer(frame.index)
        starts=[i for i in indices if i==indices[0] or p.index[i-1].month!=p.index[i].month]
        for j,name in enumerate(ASSETS):
            x=block[:,j]
            r=x[1:]/x[:-1]-1
            sampled=[signal(p.values,i,2,1) for i in starts]
            realized=[np.mean(abs(r[i-indices[0]:k-indices[0]-1])) for i,k in zip(starts,starts[1:]+[indices[-1]+1])]
            won=[int(s.argmax())==j for m,s in sampled]
            assets.append(dict(era=era,asset=name,days=len(x),months=len(starts),leaders=sum(won),
                total_pct=100*(x[-1]/x[0]-1),vol_pct=np.std(r,ddof=1)*np.sqrt(252)*100,dd_pct=dd(x),
                mean_abs_pct=100*np.abs(r).mean(),mean_ratio=np.mean([s[j] for m,s in sampled]),
                next_abs_pct=100*np.mean(realized),leader_next_abs_pct=100*np.mean(np.array(realized)[won]) if any(won) else None))
        for lag in (2,3):
            for mult in (1,2):
                info=dict(era=era,lag=lag,mult=mult)
                ref,control,u=simulate(p,era,lag,mult,False,check)
                test,logs,v=simulate(p,era,lag,mult,True,check)
                static,_,_=simulate(p,era,lag,mult,'static',check)
                low,high=interval(v-u)
                diff=test['net']-ref['net']
                scores.append(dict(**info,**{'equal_'+k:x for k,x in ref.items()},**test,delta=diff,
                                   static_net=static["net"],static_dd=static["dd"],vs_static=test["net"]-static["net"],mean_pp=100*np.mean(v-u),low_pp=low,high_pp=high,
                                   passed=diff>0 and test['dd']<15 and test['ex5']>0 and low>0))
                for row,c in zip(logs,control,strict=True):
                    monthly.append(dict(**info,**row,equal_end=c['end'],equal_fee=c['fee']))
    for name,rows in [('scores',scores),('monthly',monthly),('markets',assets)]:
        pd.DataFrame(rows).to_csv(out/(name+'.csv'),index=False,float_format='%.8f')


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
