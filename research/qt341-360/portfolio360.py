"""One simultaneous three-leg event is one Kelly observation."""
from pathlib import Path
import sys
import pandas as pd
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'qt261-280'))
from wallet import weight


def load():
    a=pd.read_csv(root/'btc111-120/paths.csv')
    a=a[(a.minute==240)&(a.year>=2025)&(a.reason=='observed')].set_index('date').sort_index()
    legs=pd.read_csv('legs.csv')
    if not a.index.is_unique or not a.state.isin(['inside','held','reclaimed']).all() or not (pd.to_datetime(a.index).to_series().diff().dropna().dt.days>=4).all():
        raise ValueError('calendar')
    if len(legs)!=12*len(a) or not np.isfinite(legs.ret).all() or (legs.ret< -1).any():
        raise ValueError('invalid return')
    grids={}
    for key,g in legs.groupby(['minute','bp']):
        rows={}
        for d,v in g.groupby('date'):
            if len(v)!=3 or v.coin.nunique()!=3 or not (v.side==a.loc[d,'side']).all():
                raise ValueError(d)
            rows[d]=v.ret.tolist()
        if set(rows)!=set(a.index):
            raise ValueError(key)
        grids[key]=rows
    return a,grids


def replay(a,grid,arm,bp,ref=None):
    history=[]
    nav=peak=1000.
    fixed=high=1000.
    dd=fdd=0.
    rows=[]
    for d,r in a.iterrows():
        ok=arm!='outside' or r.state!='inside'
        w=weight([sum(x)/3 for x in history]) if ok else 0.
        if ok and ref and abs(ref([x[:] for x in history])-w)>1e-10:
            raise ValueError('Kelly difference')
        x=grid[d]
        if r.year==2026:
            m=w*nav
            if not 0<=m<=.01*nav:
                raise ValueError('budget')
            ret=sum(x)/3
            pnl=sum(m/3*y for y in x)
            nav+=pnl
            fixed*=1+.01*ret*ok
            peak=max(peak,nav)
            high=max(high,fixed)
            dd=max(dd,1-nav/peak)
            fdd=max(fdd,1-fixed/high)
            rows.append(dict(arm=arm,bp=bp,date=d,state4h=r.state,phase=r.phase,side=r.side,
                             eligible=ok,prior=len(history),weight=w,margin=m,notional=3*m,
                             basket_return=ret,pnl=pnl,kelly=nav,fixed=fixed))
        if ok:
            history.append(x)
    v=[r for r in rows if r['eligible']]
    rs=sorted(r['basket_return'] for r in v)
    def control(x):
        return 1000*np.prod(1+.01*np.array(x))
    if not np.isclose(control(rs),fixed,rtol=0,atol=1e-8):
        raise ValueError('fixed')
    result=dict(arm=arm,bp=bp,n=len(v),used=sum(r['weight']>0 for r in v),
                fixed=fixed,fixed_dd=100*fdd,kelly=nav,kelly_dd=100*dd,
                no_best=control(rs[:-1]),no_top3=control(rs[:-3]))
    return result,rows


def main(ref=None):
    a,grids=load()
    totals,tape,diag=[],[],[]
    for bp in (11,22):
        for arm in ('early','wait','outside'):
            grid=grids[20 if arm=='early' else 245,bp]
            total,rows=replay(a,grid,arm,bp,ref)
            totals.append(total)
            tape.extend(rows)
            x=np.array([grid[r['date']] for r in rows if r['eligible']])
            # Rank slots across events, not fixed symbols. Joint vs diagonal variance.
            cov=np.cov(x.T)
            diag.append(dict(arm=arm,bp=bp,rank_corr=np.corrcoef(x.T)[np.triu_indices(3,1)].mean(),
                             joint_variance=cov.sum()/9,diagonal_variance=cov.trace()/9,
                             all_loss=(x.max(axis=1)<0).sum()))
    for name,obj in [('accounts',totals),('ledger',tape),('dependence',diag)]:
        pd.DataFrame(obj).to_csv(name+'.csv',index=False,float_format='%.12g')

if __name__=='__main__':
    main()
