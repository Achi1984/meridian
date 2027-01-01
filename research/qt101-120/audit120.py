"""Offline diagnostic on pre-existing model returns. No order routing."""
from pathlib import Path
from hashlib import sha256
import json
import numpy as np
import pandas as pd
from portfolio import weights
from stability import path_metrics
import study100
from contextlib import chdir

def history():
    with chdir("../qt81-100"):
        return study100.history()

def eligibility():
    with chdir("../qt81-100"):
        return study100.eligibility()
from trader import COST

PINS={'monthly':'575073a94e73c73c8db05322d814f283e41b60a741d9025c448fa0ac5a256249',
      'marks':'11c3a3e433a5c3ae82327f4cd7f92cebc784857f3d2b327de8dec9feeabfc3ef'}


def read(name):
    path=Path('../qt81-100')/(name+'.csv')
    if sha256(path.read_bytes()).hexdigest()!=PINS[name]:
        raise ValueError('input revised')
    return pd.read_csv(path)


def strata():
    m=read('monthly')
    t=pd.read_csv('../qt41-60/targets.csv').rename(columns={'first_open':'start','RE134':'etf'})
    d=m.merge(t[['era','start','etf','trend']],on=['era','start','trend'],validate='many_to_one')
    if len(d)!=len(m):
        raise ValueError('unmatched ETF state')
    d['bp']=10000*(d.RE134-d.RE81)
    rows=[]
    for year in ['all',None]:
        d['year']=year if year else d.start.str[:4]
        for keys,g in d.groupby(['era','cost','lag','year','etf']):
            off=g[g.trend==0].bp
            on=g[g.trend==1].bp
            rows.append(dict(zip(['era','cost','lag','year','etf'],keys),off=len(off),on=len(on),
                             off_bp=off.mean(),on_bp=on.mean(),contrast_bp=on.mean()-off.mean()))
    return pd.DataFrame(rows)


def downside(x):
    out=[]
    for col in ['net','stress']:
        for scale in [1.,.25]:
            r=x[col]*scale
            capital=1000*(1+r).cumprod().shift(1,fill_value=1.)
            losses=(r*capital).clip(upper=0.)
            worst=losses.nsmallest(5).sum()
            end,dd=path_metrics([r])
            out.append(dict(case=col,scale=scale,end_usd=1000*end[0],dd_pct=100*dd[0],
                   worst_entry=r.idxmin(),worst_pct=r.min()*100,negative=int((r<0).sum()),
                   five_worst_usd=worst,all_losses_usd=losses.sum(),share_pct=100*worst/losses.sum()))
    return pd.DataFrame(out)


METHODS=['equal','inverse_vol','fixed_quarter','joint_quarter']


def targets(r):
    if len(r)<12 or not np.isfinite(r).all() or r.min()<=-1:
        raise ValueError('incomplete training')
    vol=r.std(axis=0,ddof=1)
    if min(vol)<=1e-14:
        raise ValueError('undefined volatility')
    return np.array([[.5,.5],vol[::-1]/sum(vol),[.125,.125],weights(r)/4])


def portfolio_path(frame,fee,reference=None):
    r=frame[['RE134','residual']].to_numpy(dtype=float)
    if (len(r)<14 or not np.isfinite(r).all() or r.min()<=-1 or fee not in COST.values() or
        not frame.index.equals(pd.date_range(frame.index[0],periods=len(frame),freq='7D'))):
        raise ValueError('invalid series')
    # Four independent accounts, USD 1,000 each. Last close is a sale.
    previous=np.zeros((4,2))
    wealth=np.full(4,1000.)
    fees=np.zeros(4)
    turns=np.zeros(4)
    trace=[]
    curve=[wealth.copy()]
    for i in range(13,len(r)):
        w=targets(r[:i-1])
        if w.min()<0 or np.any(w.sum(axis=1)>1+1e-10):
            raise ValueError('invalid exposure')
        after=wealth.copy()
        for _ in range(16):
            turn=np.abs(after[:,None]*w-previous).sum(axis=1)
            after=wealth-turn*fee
        if not np.allclose(wealth-after,fee*np.abs(after[:,None]*w-previous).sum(axis=1),rtol=0,atol=1e-8):
            raise ValueError('fees')
        if reference:
            for j in range(len(w)):
                assets,cash,cost=reference(previous[j].tolist(),float(max(0,wealth[j]-previous[j].sum())),
                                           w[j].tolist(),fee)
                np.testing.assert_allclose([*assets,cash,cost],
                    [*(w[j]*after[j]),after[j]*(1-w[j].sum()),fee*turn[j]],atol=1e-7,rtol=0)
        fees+=fee*turn
        turns+=turn
        previous=after[:,None]*w*(1+r[i])
        wealth=after*(1-w.sum(axis=1))+previous.sum(axis=1)
        if i==len(r)-1:
            sale=previous.sum(axis=1)
            if reference:
                for j in range(len(w)):
                    a,c,f=reference(previous[j].tolist(),float(max(0,wealth[j]-sale[j])),[0.,0.],fee)
                    np.testing.assert_allclose([*a,c,f],[0,0,wealth[j]-sale[j]*fee,sale[j]*fee],atol=1e-7,rtol=0)
            wealth-=sale*fee
            fees+=sale*fee
            turns+=sale
        curve.append(wealth.copy())
        for j,label in enumerate(METHODS):
            trace.append(dict(entry=frame.index[i].date(),known=i-1,method=label,
                              re134=w[j,0],residual=w[j,1],equity=wealth[j]))
    c=np.array(curve)
    draw=(1-c/np.maximum.accumulate(c,axis=0)).max(axis=0)
    return [dict(method=m,end_usd=wealth[j],dd_pct=100*draw[j],turnover=turns[j],
                 fees=fees[j],weeks=len(r)-13) for j,m in enumerate(METHODS)],trace


def run(x,reference=None):
    results,trace=[],[]
    for (cost,lag),g in read('marks').groupby(['cost','lag']):
        g.index=pd.to_datetime(g.entry,utc=True)
        if not g.index.equals(x.index):
            raise ValueError('mismatched entries')
        g['residual']=x['net' if cost=='base' else 'stress']
        stats,ledger=portfolio_path(g,COST[cost],reference)
        # Additional post hoc benchmark, no new settings.
        fee=COST[cost]
        ref=1000*np.prod(1+g.RE134.iloc[13:])*(1-fee)/(1+fee)
        for row in stats:
            row['posthoc_re134_usd']=ref
        for rows,target in [(stats,results),(ledger,trace)]:
            target.extend(dict(cost=cost,lag=lag,**row) for row in rows)
    return pd.DataFrame(results),pd.DataFrame(trace)


if __name__=='__main__':
    data=history()['residual']
    portfolio,log=run(data)
    for name,table in [('strata',strata()),('downside',downside(data)),('portfolio',portfolio),('log',log)]:
        table.to_csv(name+'.csv',index=False,float_format='%.10g')
    Path('availability.json').write_text(json.dumps(eligibility(),indent=2)+'\n')
