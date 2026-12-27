"""Chronological replay. A rejected signal is never queued for later."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from events51 import Q,MODELS
import risk51


def choose(rows,limit):
    active={}
    taken,reason=[],[]
    cash=1000.
    for i,(t,end,s,net) in enumerate(rows):
        for sym,(close,value) in list(active.items()):
            if close<=t:
                cash+=value
                del active[sym]
        if s in active:
            reason.append('symbol')
        elif len(active)>=limit:
            reason.append('full')
        elif cash<100.14:
            reason.append('cash')
        else:
            active[s]=(end,100.14+net)
            cash-=100.14
            reason.append('')
            taken.append(i)
    return taken,reason


def band(v):
    n=len(v)
    starts=np.random.default_rng(2351).integers(n,size=(10000,(n+3)//4))
    ids=((starts[:,:,None]+np.arange(4))%n).reshape(10000,-1)[:,:n]
    return np.percentile(np.asarray(v)[ids].mean(axis=1),[.5,99.5])


def stress(v):
    return sum(v)-sum(sorted(x for x in v if x>0)[-5:])


def book(g,algo,model,limit,check):
    rows=[(int(r.entry),int(r.entry+getattr(r,model+'_step')*Q),r.symbol,
           float(getattr(r,model)),int(r.entry+96*Q),float(r.base)) for r in g.itertuples()]
    if limit==3:
        rows.extend((int(r.entry),int(r.exit),'ALGO',float(r.base),int(r.exit),float(r.base))
                    for r in algo.itertuples())
    rows.sort(key=lambda r:(r[0],r[2]=='ALGO',r[2]))
    taken,reason=choose([x[:4] for x in rows],limit)
    if check and taken!=check([x[:3] for x in rows],limit):
        raise ValueError('seat mismatch')
    frame=pd.DataFrame(rows,columns=['entry','exit','symbol','net','anchor','base'])
    frame['reason']=reason
    frame['pnl']=frame.net.where(frame.reason=='',0.)
    return frame


def drawdown(values):
    peak=np.maximum.accumulate(values)
    return 100*max(1-values/peak)


def marked(g,tracks,accepted,m):
    segments=[np.array([1000.])]
    for ix in g.index[accepted.to_numpy()]:
        values=tracks[ix,:,:int(g.at[ix,m+'_step'])+1]
        segments.append(segments[-1][-1]+values[0,values[2]>0])
    return drawdown(np.concatenate(segments))


def run(out,check=None):
    tracks=np.load(out/'tracks.npy',mmap_mode='r')
    df=pd.read_csv(out/'events.csv')
    algos=pd.read_csv(out/'algo_rows.csv')
    results,ignored,isolated=[],[],[]
    for (market,bp),g in df.groupby(['market','bp'],sort=False):
        era='early' if market=='early' else 'OKX'
        algo=algos[(algos.era==era)&(algos.bp==bp)]
        a,z=risk51.WINDOWS[era]
        grid=pd.period_range(pd.Timestamp(a,unit='ms'),pd.Timestamp(z-1,unit='ms'),freq='W-SUN')
        def weeks(pnl,stamps):
            return pnl.groupby(pd.to_datetime(stamps,unit='ms').dt.to_period('W-SUN')).sum().reindex(grid,fill_value=0.)
        for label,h in [('all',g),('positive24',g[g.base>0]),('weak4',g[g.net4<=0])]:
            isolated.append(dict(market=market,bp=bp,group=label,n=len(h),
                **{m:h[m].sum() for m in ['fix48','fix72',*MODELS]},
                better48=(h.fix48>h.base).sum(),better72=(h.fix72>h.base).sum(),
                lost48=(h.fix48<=0).sum(),lost72=(h.fix72<=0).sum(),
                dyn_held=(h.dynamic_step>97).sum(),dyn_full=(h.dynamic_step==288).sum()))
        for limit in (1,3):
            for m in MODELS:
                key=dict(market=market,bp=bp,slots=limit,model=m)
                f=book(g,algo,m,limit,check)
                if m=='base':
                    baseline=f
                if not f[['entry','symbol','anchor']].equals(baseline[['entry','symbol','anchor']]):
                    raise ValueError('population')
                accepted=f.reason==''
                old=baseline.reason==''
                same=accepted&old
                skip=f[~accepted]
                for r in skip.itertuples():
                    ignored.append(dict(**key,entry=r.entry,symbol=r.symbol,reason=r.reason,
                                        baseline=r.base,alternative=r.net))
                change=f.pnl-baseline.pnl
                lo,hi=band(weeks(change,f.anchor))
                x=f.loc[accepted,'pnl']
                actual=weeks(x,f.loc[accepted,'exit'])
                timing=change[same].sum()
                missed=baseline.pnl[old&~accepted].sum()
                new=f.pnl[accepted&~old].sum()
                if abs(timing-missed+new-change.sum())>1e-7:
                    raise ValueError('attribution')
                closed=f[accepted].groupby('exit').pnl.sum().cumsum()
                dd_closed=drawdown(np.r_[1000.,1000.+closed])
                dd15=delay_count=delay_net=None
                if limit==1:
                    if list(g.entry)!=list(f.entry) or g.entry.duplicated().any():
                        raise ValueError('path order')
                    dd15=marked(g,tracks,accepted,m)
                    waiting=f.loc[accepted & (f.exit==f.anchor+Q),'anchor']
                    delay=skip[skip.entry.isin(waiting)]
                    delay_count,delay_net=len(delay),delay.base.sum()
                results.append(dict(**key,n=len(f),filled=len(x),skipped=len(skip),
                    same_symbol=(skip.reason=='symbol').sum(),full=(skip.reason=='full').sum(),
                    no_cash=(skip.reason=='cash').sum(),net=x.sum(),delta=change.sum(),
                    dd_closed=dd_closed,dd15=dd15,delay_count=delay_count,delay_net=delay_net,
                    common_delta=timing,missed_net=missed,new_net=new,
                    ex5=stress(x),ex5_weeks=stress(actual),low=lo,high=hi,
                    passed=lo>0 and min(stress(x),stress(actual),sum(x))>0))
    for label,rows in [('accounts',results),('isolated',isolated),('skipped',ignored)]:
        pd.DataFrame(rows).to_csv(out/(label+'.csv'),index=False,float_format='%.8f')


if __name__=='__main__':
    run(Path(sys.argv[1]))
