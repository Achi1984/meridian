"""Diagnostic portfolio of two synchronous QT01 NAVs. No broker connection."""
import numpy as np
import pandas as pd
from benchmark import cases
from kelly import fraction
from stability import path_metrics,simulate
from trader import COST


def weights(r):
    r=np.asarray(r,float)
    if r.ndim!=2 or r.shape[1]!=2 or not r.size or not np.isfinite(r).all() or r.min()<=-1:
        raise ValueError('invalid return matrix')
    # Maximize the concave log objective. Solve the three edges exactly first.
    a,b=r.T
    z=fraction((a-b)/(1+b))
    edges=np.array([[fraction(a),0],[0,fraction(b)],[z,1-z]])
    w=edges[np.argmax(np.log1p(r@edges.T).sum(axis=0))]
    for _ in range(60):
        d=r/(1+r@w)[:,None]
        gradient=d.sum(axis=0)
        gap=max(0.,*gradient)-w@gradient
        if gap<1e-10:
            return w
        # On an optimal edge with an inward ascent direction, find the
        # interior optimum by a feasible, damped Newton step.
        step=np.linalg.lstsq(d.T@d,gradient,rcond=None)[0]
        if gradient@step<=0:
            break
        for j in range(55):
            trial=w+step*2.**(-j)
            if (trial.min()>=0 and trial.sum()<=1 and
                    np.log1p(r@trial).sum()>=np.log1p(r@w).sum()-1e-14):
                w=trial
                break
        else:
            break
    # Conditional optimum of y for each x, then bisection on envelope slope.
    lo,hi=0.,1.
    for _ in range(50):
        x=(lo+hi)/2
        y=(1-x)*fraction(b*(1-x)/(1+a*x))
        g=r.T@(1/(1+a*x+b*y))
        if g[0]>max(0.,g[1]):
            lo=x
        else:
            hi=x
    w=np.array([x,y])
    if max(0.,*g)-w@g>1e-7:
        raise ArithmeticError('solution not certified')
    return w


def targets(r):
    single=np.array([fraction(x) for x in r.T])
    return np.array([weights(r)/4,single/(4*max(1.,single.sum())),[.125,.125]])


def rebalance(values,cash,goal,fee):
    if (not np.isfinite([*values,cash,*goal,fee]).all() or min(*values,cash,*goal,fee)<-1e-10
            or goal.sum()>.25000000001 or not 0<=fee<1):
        raise ValueError('allocation')
    gross=values.sum()+cash
    post=gross
    for _ in range(40):
        post=gross-fee*np.abs(post*goal-values).sum()
    new=post*goal
    if abs(gross-post-fee*np.abs(new-values).sum())>1e-9 or post<=0:
        raise ArithmeticError('fee')
    return new,post-new.sum(),gross-post


def schedule(nav):
    if not nav.index.is_monotonic_increasing or nav.index.has_duplicates or not (
            np.isfinite(nav.values).all() and nav.values.min()>0):
        raise ValueError('bad series')
    months=nav.index.to_period('M')
    ends=np.flatnonzero(months[:-1]!=months[1:])
    if len(ends)<13 or not np.all(np.diff(months[ends].asi8)==1):
        raise ValueError('month gap or short history')
    # Ignore the first partial month and the unfinished terminal month.
    moves=nav.values[ends[1:]]/nav.values[ends[:-1]]-1
    return {ends[i]+1:targets(moves[:i]) for i in range(12,len(ends)) if ends[i]+1<len(nav)-1}


def scenario(nav,cost):
    plan=schedule(nav)
    if not plan:
        raise ValueError('no usable month')
    begin=min(plan)
    prices=nav.to_numpy()
    values=np.zeros((3,2))
    cash=np.ones(3)*1000
    history=[]
    records=[]
    fees=np.zeros(3)
    methods=['joint','separate','fixed']
    for i in range(begin,len(nav)):
        values*=prices[i]/prices[i-1]
        final=i==len(nav)-1
        if final or i in plan:
            for j,label in enumerate(methods):
                goal=np.zeros(2) if final else plan[i][j]
                values[j],cash[j],paid=rebalance(values[j],cash[j],goal,COST[cost])
                fees[j]+=paid
                records.append(dict(method=label,signal=None if final else nav.index[i-1].date(),
                    date=nav.index[i].date(),re134=goal[0],re81=goal[1],fee=paid,final=final))
        history.append(cash+values.sum(axis=1))
    path=pd.DataFrame(history,index=nav.index[begin:],columns=methods)
    months=path.groupby(path.index.to_period('M')).last().to_numpy()
    r=months/np.vstack(([1000]*3,months[:-1]))-1
    ret=path.to_numpy()/np.vstack(([1000]*3,path.to_numpy()[:-1]))-1
    terminal,dd=path_metrics(ret.T)
    days=(path.index[-1]-path.index[0]).days
    risk=np.std(ret[1:],axis=0,ddof=1)*np.sqrt(252)
    summary=[]
    for j,m in enumerate(methods):
        summary.append(dict(method=m,start=path.index[0].date(),end=path.index[-1].date(),
           end_usd=1000*terminal[j],fees=fees[j],annual_pct=100*(terminal[j]**(365.2425/days)-1),
           max_dd_pct=dd[j]*100,vol_pct=risk[j]*100,
           avg_weight_pct=100*np.mean([p[j].sum() for p in plan.values()])))
    return summary,records,simulate(r,methods),r


def pairs():
    groups={}
    for (era,cost,lag,name),events in cases():
        start=next(i for i,e in enumerate(events) if e['signal_date'])
        e=events[start:]
        groups.setdefault((era,cost,lag),{})[name]=pd.Series(
            [x['equity'] for x in e],index=pd.to_datetime([x['date'] for x in e]))
    if len(groups)!=8:
        raise ValueError('missing scenarios')
    for key,g in groups.items():
        nav=pd.DataFrame(g)[['RE134','RE81']]
        if nav.isna().any().any():
            raise ValueError('asynchronous')
        yield key,nav


def main():
    tables=[[],[],[]]
    for (era,cost,lag),nav in pairs():
        for rows,items in zip(tables,scenario(nav,cost)[:3]):
            rows.extend(dict(era=era,cost=cost,lag=lag,**x) for x in items)
    for name,rows in zip(['portfolio','orders','portfolio_stress'],tables):
        pd.DataFrame(rows).to_csv(name+'.csv',index=False,float_format='%.10g')


if __name__=='__main__':
    main()
