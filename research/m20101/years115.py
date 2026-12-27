"""Entry cohorts for the exit-only intervention. No annual portfolio resets."""
from collections import defaultdict
from pathlib import Path
import math,sys
from impact import journal
from engine import B,day,save
from trades81 import rounded


def years(out):
    rows=defaultdict(list)
    for model in ('fixed','exit'):
        for era in ('early','OKX'):
            for bp in (7,14):
                for row in journal(out/f'{model}_{era}_{bp}.csv'):
                    if row['base']==B:
                        rows[bp,day(int(row['entry'])).year,model].append(row)
    for bp in (7,14):
        for year in range(2022,2027):
            base,modified=(rows[bp,year,m] for m in ('fixed','exit'))
            def longs(group):
                return {(r['entry'],r['symbol']):r for r in group if r['sleeve']=='long'}
            before,after=map(longs,(base,modified))
            if before.keys()!=after.keys():
                raise ValueError('membership')
            earlier=[k for k in before if int(after[k]['exit'])<int(before[k]['exit'])]
            old,new=(math.fsum(float(r['pnl']) for r in g) for g in (base,modified))
            yield dict(year=year,bp=bp,longs=len(before),earlier=len(earlier),
                       improved=sum(float(after[k]['pnl'])>float(before[k]['pnl']) for k in earlier),
                       fixed_rotation=old,exit_rotation=new,delta=new-old)


if __name__=='__main__':
    out=Path(sys.argv[1])
    save(out/'years115.csv',rounded(years(out)))
