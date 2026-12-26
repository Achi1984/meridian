"""Descriptive comparisons, not trading rules. Forward columns never enter accounts."""
import csv
from pathlib import Path
from statistics import median
from history import guard
from portfolio120 import write


def groups(records):
    for period in ('all','2024-25','2026'):
        for scope in ('all','bear','nonbear'):
            for sign in ('profit','loss'):
                keep=[r for r in records if
                      (period=='all' or (r['signal'][:4]=='2026')==(period=='2026')) and
                      (scope=='all' or (r['phase']=='bear')==(scope=='bear')) and
                      (float(r['net'])>0 if sign=='profit' else float(r['net'])<0)]
                if not keep:
                    continue
                row=dict(period=period,scope=scope,sign=sign,n=len(keep),
                         episodes=len(set(r['episode'] for r in keep)),
                         net=sum(float(r['net']) for r in keep),
                         liquidation_windows=sum(bool(r['short_liqs']) for r in keep))
                for field in ('exhaustion','oi','breadth','higher_1h','higher_4h','higher_24h'):
                    known=[r[field] for r in keep if r[field]!='']
                    row[field+'_n']=len(known)
                    row[field+'_yes']=known.count('True')
                for k in ('oi_change','return1h'):
                    obs=[float(r[k]) for r in keep if r[k]!='']
                    row[k+'_median']=median(obs) if obs else None
                yield row


if __name__=='__main__':
    guard()
    with Path('trades135.csv').open() as source:
        write('diagnosis135.csv',list(groups(list(csv.DictReader(source)))))
