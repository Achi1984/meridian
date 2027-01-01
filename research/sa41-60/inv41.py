"""SA41–45. Register snapshots, not a population of independent hypotheses."""
import hashlib
import json
from pathlib import Path
import pandas as pd

PINS={'variants.csv':'518672a6e706be6861432a1c869ba070062f901fa246b1c6acbb3e5332d6720d',
      'inventory.csv':'d79b5e7389de8e902472cb919f0dede5e7e6a493a5af5bc30b09354c1bb18bdd',
      'exits.csv':'08aacc011cd93e7a39089e240f2a50c62a2453c836ee959d89a1558cf7c7b507'}
CUT=pd.Timestamp('2027-01-01T09:07:50Z')
ID='strategy_id'


def registry(raw, inventory):
    fields=['usable','net_closed','ex_top3','unit','closed','verdict']
    if raw[ID].isna().any() or raw.groupby(ID)[fields].nunique(dropna=False).max().max()>1:
        raise ValueError('conflicting or missing ID')
    base=raw.drop_duplicates(ID).set_index(ID).sort_index()
    inv=inventory.set_index(ID,verify_integrity=True).sort_index()
    pd.testing.assert_frame_equal(base[fields],inv[fields])
    return base.assign(review=inv.review)


def paired_exit_check(exits,d):
    if exits.duplicated([ID,'exit_ms']).any():
        raise ValueError('duplicate exit')
    result={}
    for key,g in exits.groupby(ID):
        x=d.loc[key]
        s=g.net
        rest=s.sum()-s.nlargest(3).sum()
        if (len(s)!=x.closed or s.isna().any() or abs(s.sum()-x.net_closed)>1e-7
                or abs(rest-x.ex_top3)>1e-7):
            raise ValueError('ledger discrepancy')
        result[key]=dict(n=len(s),net=round(s.sum(),6),without_top3=round(rest,6))
    # ALGO model durations in minutes. Entry times are inferred from scheduled exits.
    starts=[set(exits.loc[exits[ID]==key,'exit_ms']-minutes*60000)
            for key,minutes in [('algo-120/V12.61',120),('algo-240/V12.67',240)]]
    return dict(models=result,inferred_shared_algo_starts=len(starts[0]&starts[1]),
                inferred_unique_algo_starts=len(starts[0]|starts[1]),
                exits_after_cut=int((pd.to_datetime(exits.exit_ms,unit='ms',utc=True)>CUT).sum()))


def report():
    for path,pin in PINS.items():
        if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=pin:
            raise ValueError('unrecognized evidence '+path)
    raw,inv,exits=map(pd.read_csv,PINS)
    d=registry(raw,inv)
    sources=d.groupby('source').size()
    stamps=pd.to_datetime(d.data_utc,utc=True)
    valid=d[d.usable & (d.closed>0) & d.net_closed.notna()]
    pos=valid[valid.net_closed>0]
    archive=d.loc[(d.verdict=='STOPPEN') & (d.net_closed<0) & d.usable,
                  ['review','closed','unit','net_closed','source','data_utc']].copy()
    if not archive.review.eq('Forschungsarchiv').all():
        raise ValueError('requires manual review')
    archive['recommendation']='Forschungsarchiv beibehalten'
    archive['runtime_change']=False
    audit=dict(cutoff_utc=CUT.isoformat(),rows=len(raw),unique_ids=len(d),
        repeated_ids=sorted(set(raw.loc[raw.duplicated(ID),ID])),
        exact_source_labels=len(sources),shared_labels=int((sources>1).sum()),
        ids_in_shared_sources=int(sources[sources>1].sum()),largest_source_groups=sources.nlargest(5).to_dict(),
        independent_trials=None,selection_adjusted_probability=None,
        usable_closed_net=len(valid),median_closures=float(valid.closed.median()),
        loss=int((valid.net_closed<0).sum()),flat=int((valid.net_closed==0).sum()),
        positive=len(pos),positive_under_ten_closures=int((pos.closed<10).sum()),
        too_few_to_remove_three=int((pos.closed<=3).sum()),
        evaluable_top3=int(((pos.closed>3)&pos.ex_top3.notna()).sum()),
        nonpositive_after_three_with_trades=int(((pos.closed>3)&(pos.ex_top3<=0)).sum()),
        positive_without_top3=int((pos.ex_top3>0).sum()),
        nonpositive_without_top3=int((pos.ex_top3<=0).sum()),unknown_top3=int(pos.ex_top3.isna().sum()),
        positive_survivors=pos.index[pos.ex_top3>0].tolist(),
        protected=int((d.verdict=='GESCHÜTZT').sum()),registered_archive=len(archive),
        new_archive_recommendations=0,latest_register_utc=stamps.max().isoformat(),
        missing_register_time=int(stamps.isna().sum()),dated_after_cut=int((stamps>CUT).sum()),
        exits=paired_exit_check(exits,d))
    return audit,archive


if __name__=='__main__':
    audit,archive=report()
    Path('inv41.json').write_text(json.dumps(audit,indent=2,allow_nan=False)+'\n')
    archive.to_csv('archive41.csv')
