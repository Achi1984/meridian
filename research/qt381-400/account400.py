"""One allocation for all four legs. Each hour ends before the next signal."""
from pathlib import Path
import sys
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'qt261-280'))
from wallet import weight


def replay(a):
    nav=peak=fixed=high=1000.
    dd=fdd=0.
    hist=[]
    tape=[]
    for r in a.reset_index().itertuples():
        if r.time.year==2026:
            w=weight(hist)
            margin=w*nav
            nav+=margin*r.ret
            fixed*=1+.01*r.ret
            high=max(high,fixed)
            peak=max(peak,nav)
            dd=max(dd,1-nav/peak)
            fdd=max(fdd,1-fixed/high)
            tape.append(dict(time=r.time,prior=len(hist),weight=w,margin=margin,ret=r.ret,
                             fixed=fixed,kelly=nav))
        hist.append(r.ret)
    x=np.array([r['ret'] for r in tape])
    return dict(n=len(x),wins=sum(x>0),mean_bp=x.mean()*10000/3,used=sum(r['weight']>0 for r in tape),
                fixed=fixed,kelly=nav,dd_fixed=fdd*100,dd_kelly=dd*100,
                no_best=1000*np.prod(1+.01*np.sort(x)[:-1])),tape


def run():
    e=pd.read_csv(ROOT/'btc131-140/events.csv',parse_dates=['time'])
    e=e[(e.time.dt.year>=2025)&(e.side!=0)].set_index('time')
    if not e.index.is_unique or not e.index.is_monotonic_increasing or len(e)!=310:
        raise ValueError('calendar')
    x=pd.read_csv('legs.csv',parse_dates=['time'])
    if len(x)!=8*len(e) or x.duplicated(['time','mode','coin']).any():
        raise ValueError('legs')
    rows,tape,expo=[],[],[]
    for mode in ('btc','raw','residual'):
        if mode=='btc':
            a=e.copy()
        else:
            d=x[x['mode']==mode].copy()
            d['signed']=d.beta*d.side
            g=d.groupby('time')
            if not (g.size()==4).all() or not (g.side.sum()==0).all() or not d.side.isin([-1,1]).all():
                raise ValueError('unbalanced')
            a=g[['r11','r22','signed']].mean()
            if not a.index.equals(e.index):
                raise ValueError('missing basket')
            a['passed']=e.passed
            for y,z in a.groupby(a.index.year):
                expo.append(dict(mode=mode,year=y,n=len(z),mean_abs_beta=z.signed.abs().mean(),
                                 max_abs_beta=z.signed.abs().max()))
        for f in (0,1):
            for bp in (11,22):
                b=a[a.passed>=f].copy()
                b['ret']=b['r'+str(bp)]
                if not np.isfinite(b.ret).all() or b.ret.min() < -1:
                    raise ValueError('return')
                stats,trades=replay(b)
                key=dict(mode=mode,volume=f,bp=bp)
                rows.append(dict(**key,**stats))
                tape.extend(dict(**key,**r) for r in trades)
    for name,obj in [('accounts',rows),('ledger',tape),('exposure',expo)]:
        pd.DataFrame(obj).to_csv(name+'.csv',index=False,float_format='%.12g')

if __name__=='__main__':
    run()
