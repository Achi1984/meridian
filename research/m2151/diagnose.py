"""Descriptive timing sensitivity. No changes to the protocol."""
from pathlib import Path
import sys
import pandas as pd
from trend51 import write


def run(out):
    choices=pd.read_csv(out/'selections.csv')
    rows=[]
    for (era,method),g in choices.groupby(['era','method']):
        left,right=[g[g.lag==lag].set_index('entry') for lag in (2,3)]
        if not left.index.equals(right.index):
            raise ValueError('calendar')
        diff=right.best_pct-left.best_pct
        changed=left.leader!=right.leader
        rows.append(dict(era=era,method=method,months=len(g)//2,
                         changed=changed.sum(),mean_change_pp=diff.mean(),lag3_better=(diff>0).sum(),
                         largest_month=diff.abs().idxmax() if changed.any() else '',largest_change_pp=diff.loc[diff.abs().idxmax()]))
    write(rows,out,'timing')
    ledger=pd.read_csv(out/'ledger.csv')
    picks=choices[choices.method=='efficiency'].copy()
    picks['month']=picks.entry.str[:7]
    pairs=[]
    for (era,mult),g in ledger.groupby(['era','mult']):
        def track(lag):
            z=g[g.lag==lag].set_index('month')
            r=100*(z.mix/z.mix.shift(fill_value=1000)-1)
            t=picks[(picks.lag==lag)&(picks.era==era)].set_index('month')
            return pd.DataFrame(dict(asset=t.leader.where(t.positive,'cash'),change=r))
        table=track(2).join(track(3),lsuffix='_2',rsuffix='_3')
        if table.isna().any().any():
            raise ValueError('dates')
        for month,r in table.iterrows():
            pairs.append(dict(era=era,mult=mult,month=month,**r.to_dict(),delta_pp=r.change_3-r.change_2))
    write(pairs,out,'mix_timing')
    s=pd.read_csv(out/'scores.csv')
    results=[]
    for model,g in s.groupby('model'):
        if len(g)!=8:
            raise ValueError('case count')
        results.append(dict(model=model,min_cagr=g.cagr_pct.min(),max_dd=g.dd_pct.max(),min_ex5=g.ex5.min(),
                            min_lower=g.low_pp.min(),cagr_pass=(g.cagr_pct>=12).sum(),dd_pass=(g.dd_pct<15).sum(),
                            stress_pass=(g.ex5>0).sum(),interval_pass=(g.low_pp>0).sum(),all_pass=g.passed.sum()))
    write(results,out,'summary')


if __name__=='__main__':
    run(Path(sys.argv[1]))
