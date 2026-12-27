"""Frozen historical comparison #2995. No connections to account systems."""
from pathlib import Path
from contextlib import chdir
from itertools import product,combinations
from hashlib import sha256
import sys
import numpy as np
import pandas as pd
import markets,portfolio71,timing,risk,trend51,core81,exposure,study22

MODELS=['RE134','satellite','cap','half_gold','half_trend']


def returns(path):
    v=np.r_[1000.,path]
    if not np.isfinite(v).all() or min(v)<=0:
        raise ValueError('invalid equity')
    return np.diff(v)/v[:-1]


def budget(paths):
    vols=np.std(paths,axis=1,ddof=1)*np.sqrt(252)
    if not np.isfinite(vols).all() or min(vols)<=0:
        raise ValueError('volatility')
    return vols,vols.min()/vols


def loss(a,b):
    if len(a)!=len(b) or not len(a) or not np.isfinite([a,b]).all():
        raise ValueError('unpaired')
    x,y=np.asarray(a)<0,np.asarray(b)<0
    joint=x&y
    edges=np.flatnonzero(np.diff(np.r_[False,joint,False]))
    longest=max(edges[1::2]-edges[::2],default=0)
    return int(x.sum()),int(y.sum()),int(joint.sum()),int(longest),float(np.mean(np.asarray(b)[x])) if x.any() else None


def gold(frame,start,mult):
    price=frame.GLD
    amount=(start-.35*mult)/(1+.0003*mult)
    if amount<=0:
        raise ValueError('gold budget')
    path=amount*price/price.iloc[0]
    path.iloc[-1]=path.iloc[-1]*(1-.0003*mult)-.35*mult
    return path


def core(e,data,cost,op,usd,dates):
    # exposure.positions uses 600 model dollars. Preserve the actual ETF ticket.
    scale=usd/600.
    fee,fixed=e.s.FEES[cost]
    try:
        e.s.FEES[cost]=(fee,fixed/scale)
        rows=list(exposure.positions(e,data,cost,op+1))
    finally:
        e.s.FEES[cost]=(fee,fixed)
    table=pd.DataFrame(rows).set_index(0).loc[dates]*scale
    return table[1],table.iloc[:,1:].values


def capped(frame,plan,c,a,start,mult):
    units=np.zeros(4)
    cash=start
    values=[]
    for i,price in enumerate(frame.values):
        if i in plan:
            w=plan[i].copy()
            j=int(w.argmax())
            w[j]=study22.limit(c[i-1] if i else 1.5*start,values[-1] if i else start,
                               a[i-1,j] if i else 0.,0.,w[j])
            new,cash,_=portfolio71.settle(units*price,cash,w,mult)
            units=new/price
        if i==len(frame)-1:
            _,cash,_=portfolio71.settle(units*price,cash,np.zeros(4),mult)
            units[:]=0
        values.append(units@price+cash)
    return np.asarray(values)


def pair_stats(paths,key,audit):
    for left,right in combinations(paths,2):
        a,b=paths[left],paths[right]
        if list(a.index)!=list(b.index):
            raise ValueError('calendar')
        x,y=returns(a),returns(b)
        na,nb,n,streak,avg=loss(x,y)
        if audit:
            audit('loss',(na,nb,n,streak,avg),x.tolist(),y.tolist())
        u,v=risk.returns(a),risk.returns(b)
        yield dict(**key,left=left,right=right,days=len(x),rho=np.corrcoef(x,y)[0,1],
            left_losses=na,right_losses=nb,both=n,streak=streak,conditional_pct=100*n/na,
            right_when_left_down_pct=100*avg,months=len(u),both_months=((u<0)&(v<0)).sum(),
            right_worst_left_month_pct=v[u.argmin()])


def archive(root):
    core81.require()
    for file,h in [('replay.py','6e4bdf5fb9b05574b88800c281b99fd1d675a0d2e0559bc813b2c015f1e97053'),
                   ('scores.csv','8f0805231decff3c2b62d3e8135931fde0f0e1670d2954bcbf78f53d1f132e08')]:
        if sha256((root.parent/'re141150'/file).read_bytes()).hexdigest()!=h:
            raise ValueError('RE141 archive')
    sys.path[:0]=[str(root),str(root.parent/'re141150')]
    import replay as r
    c,o,rate,btc,b,_=r.old.prev.inputs()
    if max(c.index.max(),btc.index.max())>pd.Timestamp(markets.END):
        raise ValueError('cutoff')
    for era,(start,end) in markets.ERAS.items():
        dates=c.loc[start:end].index
        yield era,r,r.old.inputs(c,o,rate,btc,b,dates),r.inputs(c,o,rate,btc,dates,r.targets(c,dates,btc,b))


def run(root,out,audit=None):
    root=root.resolve()
    out=out.resolve()
    sys.dont_write_bytecode=True
    panel=markets.data(root)
    src=Path(__file__).resolve().parents[1]
    prior=pd.read_csv(src/'m22/cases.csv').set_index(study22.KEY)
    refs=pd.read_csv(root.parent/'re141150/scores.csv').set_index(['era','model','cost','lag'])
    pairs,cases,stress,calibration=[],[],[],{}
    with chdir(root):
        for era,r,data,full in archive(root):
            frame=panel.loc[slice(*markets.ERAS[era])]
            plans=timing.plans(panel,era)
            for mult,op in product((1,2),repeat=2):
                cost='base' if mult==1 else 'stress'
                base,_=core(r.base,data,cost,op,1000,frame.index)
                higher=r.simulate(full,'RE141',cost,op)[0].loc[frame.index]
                if era=='late':
                    np.testing.assert_allclose(higher.iloc[-1]-1000,refs.loc[(era,'RE141',cost,op),'net'],atol=1e-6,rtol=0)
                for lag in (2,3):
                    key=dict(era=era,mult=mult,signal_lag=lag,core_open=op)
                    def candidate(model,weight):
                        amount=1000*weight
                        idle=1000-amount
                        if model=='RE134':
                            return (base if weight==1 else core(r.base,data,cost,op,amount,frame.index)[0])+idle
                        if model=='satellite':
                            return portfolio71.simulate(panel,era,lag,mult,'budget',amount)[0]+idle
                        f=.6 if model=='cap' else .5
                        c,a=core(r.base,data,cost,op,amount*f,frame.index)
                        if model=='cap':
                            second=capped(frame,plans[lag],c.values,a,amount*(1-f),mult)
                        elif model=='half_gold':
                            second=gold(frame,amount/2,mult)
                        elif model=='half_trend':
                            second=portfolio71.simulate(panel,era,lag,mult,'budget',amount/2)[0]
                        else:
                            raise ValueError('model')
                        return c+second+idle
                    paths={name:candidate(name,1.) for name in MODELS}
                    for name in MODELS[:3]:
                        old=prior.loc[tuple(key.values())+(name,)]
                        for field,value in portfolio71.summary(paths[name],base).items():
                            if abs(float(value)-float(old[field]))>1e-6:
                                raise ValueError((key,name,field))
                    parts=dict(RE134=base,RE141=higher,cap=paths['cap'],satellite=paths['satellite'],GLD=gold(frame,1000,mult))
                    pairs.extend(pair_stats(parts,key,audit))
                    idx=(mult,lag,op)
                    if era=='early':
                        train=[returns(path) for path in paths.values()]
                        calibration[idx]=budget(train)
                        if audit:
                            audit('weights',calibration[idx][1],[x.tolist() for x in train])
                    vols,w=calibration[idx]
                    for mode in (['full','matched'] if era=='late' else ['full']):
                        allocations=w if mode=='matched' else np.ones(len(w))
                        for name,share,vol in zip(MODELS,allocations,vols,strict=True):
                            eq=paths[name] if share==1 else candidate(name,share)
                            if name=='RE134':
                                control=eq
                            stats=portfolio71.summary(eq,control)
                            lo,hi=risk.block(risk.returns(eq)-risk.returns(control))
                            cases.append(dict(**key,mode=mode,model=name,invested=share*1000,
                                planned_pct=vol*share*100,realized_pct=np.std(returns(eq),ddof=1)*np.sqrt(252)*100,
                                **stats,block_low=lo,block_high=hi))
                            if era=='late':
                                for year in (2020,2022):
                                    change,dd=risk.stress(eq,year)
                                    stress.append(dict(**key,mode=mode,model=name,year=year,change=change,dd=dd))
    summary=[]
    for (mode,name),g in pd.DataFrame(cases).query("era=='late'").groupby(['mode','model'],sort=False):
        summary.append(dict(mode=mode,model=name,n=len(g),min_cagr=g.cagr_pct.min(),max_dd=g.dd_pct.max(),
            min_ex5=g.ex5.min(),min_vol=g.realized_pct.min(),max_vol=g.realized_pct.max(),
            min_invest=g.invested.min(),max_invest=g.invested.max(),passed=g.passed.sum(),block_positive=(g.block_low>0).sum()))
    for name,rows in [('pairs',pairs),('cases',cases),('crises',stress),('summary',summary)]:
        trend51.write(rows,out,name)


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
