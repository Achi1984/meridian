"""RE66–70. Run from research/re6670 with the adjacent frozen RE56 snapshot."""
from pathlib import Path
import os,sys
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path('../re5665').resolve()))
from fetch import universe
from indices import signals,ERAS,FEES

def inputs(c,o):
    state=signals(c,pd.Series(1.,index=c.index)).breakout.astype(float)
    overnight=o/c.shift()-1
    daytime=c/o-1
    strat=(1+state.shift(2)*overnight)*(1+state.shift()*daytime)-1
    asset=c.pct_change(fill_method=None)
    w=(strat.rolling(252).std()/asset.rolling(252).std()).clip(0,1).shift()
    return pd.DataFrame(dict(close=c,opening=o,target=w,normal=state.shift(),delay=state.shift(2),
                             gross=strat,benchmark=asset))

def trade(cash,qty,basis,price,target,fee,fixed):
    """Solve for the target fraction after transaction costs. Average basis on sales."""
    value=qty*price
    wealth=value+cash
    if abs(target*wealth-value)<1e-8:
        return cash,qty,basis,0.,None
    sign=1 if target*wealth>value else -1
    delta=(target*(wealth-fixed)-value)/(1+sign*fee*target)
    if abs(target*wealth-value)<=fixed and 0<target<1:
        return cash,qty,basis,0.,None
    assert sign*delta>0
    friction=abs(delta)*fee+fixed
    realized=None
    if sign>0:
        basis+=delta+friction
    else:
        removed=basis*(-delta/value)
        basis-=removed
        realized=-delta-friction-removed
    qty+=delta/price
    cash-=delta+friction
    if not target: qty=basis=0.
    assert min(qty,cash)>-1e-7
    return cash,qty,basis,friction,realized

def replay(d,model,cost,capital=1000.):
    fee,fixed=FEES[cost]
    eq=[];sales=[];cash=capital;qty=basis=total=0.
    prev=None
    for r in d.itertuples():
        t=r.Index
        if model in ['normal','delay'] or t.year!=prev:
            target={'hold':1.,'half':.5,'matched':r.target,'normal':r.normal,'delay':r.delay}[model]
            if model!='hold' or prev is None:
                cash,qty,basis,friction,p=trade(cash,qty,basis,r.opening,target,fee,fixed)
                total+=friction
                if p is not None:sales.append((t,p))
        prev=t.year
        if t==d.index[-1] and qty:
            cash,qty,basis,friction,p=trade(cash,qty,basis,r.close,0,fee,fixed)
            total+=friction
            sales.append((t,p))
        eq.append(cash+qty*r.close)
    assert abs(sum(v for _,v in sales)-(eq[-1]-capital))<1e-5
    return pd.Series(eq,index=d.index),sales,total

def mix(x,y):
    return x[0]+y[0],x[1]+y[1],x[2]+y[2]

def drawdown(values):
    curve=np.asarray(values)
    return 100*(1-curve/np.maximum.accumulate(curve)).max()

def summary(eq,sales,fees):
    p=eq.diff()
    p.iloc[0]=eq.iloc[0]-1000
    net=eq.iloc[-1]-1000
    realized=pd.Series([v for _,v in sales],index=[t for t,_ in sales])
    def adjusted(x):
        return net-x.groupby(x.index.to_period('W-SUN')).sum().clip(lower=0).nlargest(5).sum()
    return (len(sales),net,drawdown(np.r_[1000,eq.values]),100*np.std(p/eq.shift().fillna(1000),ddof=1)*np.sqrt(252),
            adjusted(realized),adjusted(p),fees)

def windows(eq):
    months=eq.groupby(eq.index.to_period('M')).last()
    out=[]
    for i in range(11,len(months)):
        first=months.index[i-11]
        last=months.index[i]
        start=months.iloc[i-12] if i>=12 else 1000
        sub=eq.loc[str(first):str(last)]
        out.append((str(first),str(last),months.iloc[i]/start-1,drawdown(np.r_[start,sub])))
    return out

def annual(eq):
    for year,x in eq.groupby(eq.index.year):
        before=eq[eq.index<x.index[0]]
        start=before.iloc[-1] if len(before) else 1000
        yield year,x.iloc[-1]/start-1,drawdown(np.r_[start,x])

def main():
    cwd=Path.cwd()
    try:
        os.chdir('../re5665')
        c,o,_=universe()
    finally:os.chdir(cwd)
    results=[];roll=[];years=[];weights=[];hist={};sources={}
    for sym in ['SPY','QQQ']:
        data=inputs(c[sym],o[sym])
        sources[sym]=data
        assert data.index.max()<=pd.Timestamp("2026-11-30")
        for era,(start,end) in ERAS.items():
            d=data.loc[start:end]
            assert d.notna().all().all()
            for year,x in d.groupby(d.index.year):
                weights.append((sym,era,year,x.index[0],x.target.iloc[0]))
            for cost in ['base','stress']:
                accounts={m:replay(d,m,cost) for m in ['hold','normal','delay','half','matched']}
                for model in ['normal','delay']:
                    accounts['mix_'+model]=mix(replay(d,model,cost,500),replay(d,'hold',cost,500))
                for model,(eq,sales,fees) in accounts.items():
                    key=(sym,era,cost,model)
                    hist[key]=eq
                    results.append((*key,*summary(eq,sales,fees)))
                    roll.extend((*key,*r) for r in windows(eq))
                    years.extend((*key,*r) for r in annual(eq))
    cols='symbol era cost model '
    df=pd.DataFrame(results,columns=(cols+'n net dd_pct vol_pct no5_sales no5_mtm fees').split())
    w=pd.DataFrame(roll,columns=(cols+'start end ret dd_pct').split())
    a=pd.DataFrame(years,columns=(cols+'year ret dd_pct').split())
    pd.DataFrame(weights,columns='symbol era year first_day fraction'.split()).to_csv('weights.csv',index=False)
    prior=pd.read_csv('../re5665/indices.csv')
    for s in df[df.model.isin(['normal','hold'])].itertuples():
        name=s.symbol+('_hold' if s.model=='hold' else '_breakout')
        r=prior[(prior.model==name)&(prior.era==s.era)&(prior.cost==s.cost)].iloc[0]
        np.testing.assert_allclose([r.net,r.dd_pct,r.no5weeks],[s.net,s.dd_pct,s.no5_sales],atol=1e-5)
    keys=cols.split()[:3]
    for tab,ext in [(w,['start','end']),(a,['year'])]:
        for control in ['matched','half','hold']:
            ref=tab[tab.model==control][keys+ext+['ret']].rename(columns={'ret':control})
            tab['vs_'+control]=tab.ret-tab.merge(ref,on=keys+ext,how='left',validate='many_to_one')[control]
    for control in ['matched','half','hold']:
        rate=w.groupby(cols.split(),sort=False)['vs_'+control].apply(lambda x:(x>1e-10).mean())
        df['win_'+control]=rate.reindex(pd.MultiIndex.from_frame(df[cols.split()])).values
    ref=df[df.model=='matched'].set_index(keys)
    df['excess']=df.net-ref.net.reindex(pd.MultiIndex.from_frame(df[keys])).values
    df['dd_diff']=df.dd_pct-ref.dd_pct.reindex(pd.MultiIndex.from_frame(df[keys])).values
    active=df.model.isin(['normal','delay','mix_normal','mix_delay'])
    df['pass_numeric']=active&(df.excess>1e-8)&(df.dd_diff<=0)&(df.win_matched>.5)&(df.no5_mtm>1e-8)&(df.no5_sales>1e-8)&(df.net>0)
    candidates=df[active].copy()
    candidates['family']=np.where(candidates.model.str.startswith('mix'),'mix','breakout')
    gate=candidates.groupby(['symbol','family']).pass_numeric.agg(['size','sum','all'])
    assert len(gate)==4 and (gate['size']==8).all()
    gate['execution_verified']=False
    gate.to_csv('gate.csv')
    for name,tab in [('scores',df),('annual',a),('rolling',w)]:
        tab.to_csv(name+'.csv',index=False,float_format='%.9f')
    return hist,sources

if __name__=='__main__':main()
