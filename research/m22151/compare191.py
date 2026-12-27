"""Fixed protocol #3005. Paired UTC exit weeks include idle weeks."""
from pathlib import Path
import sys
import pandas as pd
import numpy as np
import risk51

FEATURES=['day_pct','hour_pct','breadth_pct','relative_pp','volume_ratio']


def band(delta):
    n=len(delta)
    base=np.random.default_rng(22151).integers(n,size=(10000,(n+3)//4))
    ids=((base[:,:,None]+np.arange(4))%n).reshape(10000,-1)[:,:n]
    return np.percentile(np.asarray(delta)[ids].mean(axis=1),[.5,99.5])


def stress(values):
    return sum(values)-sum(sorted(x for x in values if x>0)[-5:])


def reject(g,rule):
    f,t=g.failed,g.tired
    if rule=='both':
        return (f==1)|(t==1),((f.isna()|t.isna())&(f!=1)&(t!=1))
    if rule in ('failed','tired'):
        return g[rule]==1,g[rule].isna()
    if rule not in ('base','short','delay'):
        raise ValueError('rule')
    return g.base.isna(),g.base.isna()


def evaluate(g,key,rule):
    start,end=risk51.WINDOWS[key['era']]
    if not ((g.entry>=start)&(g.entry<g.exit)&(g.exit<end)).all():
        raise ValueError('calendar')
    grid=pd.period_range(pd.Timestamp(start,unit='ms'),pd.Timestamp(end-1,unit='ms'),freq='W-SUN')
    dates=pd.to_datetime(g.exit,unit='ms').dt.to_period('W-SUN')
    def weekly(x):
        return x.groupby(dates).sum().reindex(grid,fill_value=0.).to_numpy()
    stop,unknown=reject(g,rule)
    x=g[rule] if rule in ('delay','short') else g.base.mask(stop,0.)
    dropped=g.base[stop]
    w=weekly(x)
    lo,hi=band(weekly(x-g.base))
    return dict(**key,rule=rule,n=len(g),unknown=unknown.sum(),skipped=stop.sum(),
        avoided=(dropped<0).sum(),missed=(dropped>0).sum(),avoided_loss=-dropped[dropped<0].sum(),
        missed_gain=dropped[dropped>0].sum(),wins=(x>0).sum(),net=x.sum(),delta=(x-g.base).sum(),
        ex5_trades=stress(x),ex5_weeks=stress(w),weeks=len(w),low=lo,high=hi,
        passed=lo>0 and min(stress(w),stress(x),sum(x))>0)


def run(out):
    table,features,annual=[],[],[]
    signals=[]
    for family,n in [('rotation',644),('algo',232)]:
        df=pd.read_csv(out/(family+'_rows.csv'))
        if len(df)!=n or df.duplicated(['entry','bp']).any() or not np.isfinite(df[['base','short','delay']]).all().all():
            raise ValueError(family)
        # Align the very same entries across cost schedules before summarising.
        if family=='algo':
            df['symbol']='ALGO'
        keys=['era','symbol','entry','exit']
        one,two=[df[df.bp==bp].set_index(keys,verify_integrity=True).sort_index() for bp in (7,14)]
        if len(one)*2!=n or not one.index.equals(two.index):
            raise ValueError('timing drift')
        pd.testing.assert_frame_equal(one[['failed','tired']],two[['failed','tired']])
        compact=one[['failed','tired','base','delay','short']].join(
            two[['base','delay','short']],lsuffix='_7',rsuffix='_14').reset_index()
        for k in ('entry','exit'):
            compact[k]=pd.to_datetime(compact[k],unit='ms').dt.strftime('%Y-%m-%dT%H:%MZ')
        signals.append(compact.assign(family=family))
        for (era,bp),g in df.groupby(['era','bp'],sort=False):
            key=dict(family=family,era=era,bp=bp)
            for rule in ('base','failed','tired','both','delay','short'):
                table.append(evaluate(g,key,rule))
            for y,h in g.groupby(pd.to_datetime(g.entry,unit='ms').dt.year):
                annual.append(dict(**key,year=y,n=len(h),base=h.base.sum(),
                    failed_delta=-h.base[h.failed==1].sum(),tired_delta=-h.base[h.tired==1].sum(),
                    both_delta=-h.base[reject(h,'both')[0]].sum(),delay=h.delay.sum(),short=h.short.sum()))
            if family=='rotation':
                for result,h in g.groupby(np.sign(g.base)):
                    features.append(dict(**key,result=int(result),n=len(h),
                        failed=h.failed.sum(),tired=h.tired.sum(),mean_net=h.base.mean(),
                        **{k:h[k].median() for k in FEATURES}))
    pd.concat(signals).to_csv(out/'signals.csv',index=False,float_format='%.8f')
    for name,rows in [('comparison',table),('features',features),('annual',annual)]:
        pd.DataFrame(rows).to_csv(out/(name+'.csv'),index=False,float_format='%.9f')


if __name__=='__main__':
    run(Path(sys.argv[1]))
