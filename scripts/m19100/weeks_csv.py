"""Write the compact table from weeks.py JSON on stdin."""
import csv
import json
import sys

writer = csv.writer(sys.stdout,lineterminator='\n')
writer.writerow(['signal_year','bp_per_side','model','exits','weeks','net','closed_dd_pct','own_ex5',
                 'common_ex5','own_ex1','own_ex2','own_ex3','own_ex4','top5_utc','mean_factor'])
for year,levels in json.load(sys.stdin).items():
    if year=='passed':
        continue
    for bp,group in levels.items():
        for name,v in group['results'].items():
            values = [v[k] for k in ('total','dd_pct','own','common')]+v['after_removal'][:4]
            values += [None]*(8-len(values))
            writer.writerow([year,bp,name,v['n'],v['weeks'],
                             *[round(x,6) if x is not None else '' for x in values],
                             ' '.join(f'{y}-W{w:02d}' for y,w in v['top']), v['mean_factor']])
