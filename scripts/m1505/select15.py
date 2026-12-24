import csv,sys
from datetime import date,timedelta
from pathlib import Path
root=Path(sys.argv[1])
def read(p):
    with open(p) as f:
        return list(csv.DictReader(f))
bn={r['coin']:r['day'] for r in read('../m14100/flags.csv')}
official={r['coin']:r for r in read(root/'official.csv')}
flags={r['coin'] for r in read(root/'flags.csv')}
with open('jobs.csv','w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['inst','coin','launch','day','binance','official','source'])
    for r in read(root/'events.csv'):
        c=r['inst'].replace('-USDT-SWAP','USDT')
        if c in flags or c not in bn or not r['first_in_archive']:
            continue
        launch=date.fromisoformat(r['first_in_archive'][:10])
        d=launch+timedelta(days=30)
        if str(launch+timedelta(days=7))!=r['day'] or not '2021-12-01'<=str(d)<='2026-11-25':
            continue
        off=official.get(c,{})
        if off and off['launch_utc'][:10]!=str(launch):
            continue
        w.writerow([r['inst'],c,launch,d,bn[c],int(bool(off)),off.get('source','')])
