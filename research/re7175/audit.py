"""RE71–75. Frozen account exports from RE70, no market-data calls."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
KEY = ['symbol', 'era', 'cost', 'model']


def read(name, extra):
    data = pd.read_csv(ROOT.parent / 're6670' / (name + '.csv'))
    return data.set_index(KEY + extra, verify_integrity=True).sort_index()


def effects(base, stress, delayed, both):
    return stress-base, delayed-base, both-delayed-stress+base


def check(ok, key):
    if not ok:
        raise ValueError(f'Inconsistent RE70 export: {key}')


def run():
    scores = read('scores', [])
    yearly = read('annual', ['year'])
    rolling = read('rolling', ['start'])
    check((len(scores), len(yearly), len(rolling)) == (56, 336, 3388), 'counts')
    months, omitted, summary, impacts = [], [], [], []
    for key, row in scores.iterrows():
        symbol, era, cost, model = key
        y, w = yearly.loc[key], rolling.loc[key]
        first, last = (2015, 2019) if era == 'early' else (2020, 2026)
        dates = pd.period_range(str(first)+'-01', str(last)+('-12' if era=='early' else '-11'), freq='M')
        check(list(y.index)==list(range(first,last+1)), key)
        check(list(w.index)==list(dates[:-11].astype(str)) and
              list(w.end)==list(dates[11:].astype(str)), key)
        check(abs(1000*((1+y.ret).prod()-1)-row.net)<1e-4, key)
        ref = key[:3]+('matched',)
        for block, benchmark in [(y, yearly.loc[ref]), (w, rolling.loc[ref])]:
            check(np.allclose(block.ret-benchmark.ret, block.vs_matched, atol=2e-9, rtol=0), key)
        if model in ('matched','hold','half'):
            continue
        majorities = 0
        for month, values in w.vs_matched.groupby(w.index.str[-2:]):
            wins = int((values>0).sum())
            majorities += int(2*wins>len(values))
            months.append((*key,month,len(values),wins,100*values.median()))
        check(abs((w.vs_matched>0).mean()-row.win_matched)<1e-8, key)
        a, b = 1+y.ret, 1+yearly.loc[ref].ret
        diff = 1000*(a.prod()/a-b.prod()/b)
        for year, value in diff.items():
            omitted.append((*key,year,value))
        summary.append((*key,majorities,int((diff>0).sum()),len(diff),diff.idxmin(),diff.min(),diff.max()))
        if cost=='base' and model.endswith('normal'):
            vals = [scores.loc[(symbol,era,c,m),'net'] for m in (model,model.replace('normal','delay'))
                    for c in ('base','stress')]
            gap = vals[-1]-scores.loc[(symbol,era,'stress','matched'),'net']
            impacts.append((symbol,era,model,vals[0],*effects(*vals),vals[-1],gap))
    for name, rows, fields in [
        ('months',months,KEY+['month','n','wins','median_pp']),
        ('omit',omitted,KEY+['excluded','gap_usd']),
        ('summary',summary,KEY+['majorities','positive_omissions','n','worst_exclusion','min_gap','max_gap']),
        ('impact',impacts,'symbol era model base cost delay interaction both gap_both'.split())]:
        pd.DataFrame(rows,columns=fields).to_csv(ROOT/(name+'.csv'),index=False,float_format='%.6f')


if __name__ == '__main__':
    run()
