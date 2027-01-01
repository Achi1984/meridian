import csv,sys
from datetime import date,timedelta
from pathlib import Path
from account import simulate
from inputs import load

def write(path,rows):
    with open(path,'w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k:round(v,8) if isinstance(v,float) else v for k,v in row.items()})

def run(signals,daily):
    rows=[]; trades=[]
    cut=date(2024,1,1)
    for rule in ('fixed','vol'):
        for weighted in (False,True):
            passed=True
            group=[]
            for block,b in [('full',signals),('early',[s for s in signals if s.day+timedelta(days=5)<cut]),
                            ('late',[s for s in signals if s.day>=cut])]:
                for fee in (10,20):
                    result,closed=simulate(b,daily,rule,weighted,fee)
                    info=dict(rule=rule,depth_weight=weighted,block=block,bp=fee)
                    group.append(dict(**info,signals=len(b),**result))
                    if block=='full': trades.extend(dict(**info,**t) for t in closed)
                    if result['n']<50 or result['net']<=0 or (fee==20 and result['ex5']<=0) or result['halted']:
                        passed=False
            for r in group: r['pass_all']=passed
            rows.extend(group)
    write('results.csv',rows)
    write('trades.csv',trades)

if __name__=='__main__': run(*load(Path(sys.argv[1])))
