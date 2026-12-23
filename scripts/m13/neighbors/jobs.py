from datetime import date,timedelta
from pathlib import Path
import csv,sys,hashlib
def jobs(root):
    events=root/'events2329.csv'
    assert hashlib.sha256(events.read_bytes()).hexdigest()=='5c1a8b49b70f71f014799a6bea9c7f65f285762ae90393dbec16f37b91a9500c'
    first={}
    with events.open() as f:
        for r in csv.DictReader(f):
            d=date.fromisoformat(r['day'])-timedelta(days=int(r['age']))
            assert first.setdefault(r['coin'],d)==d
    btc={}
    for i in range(8):
        with (root/f'days{i}.csv').open() as f:
            for c,d,x,_,v in csv.reader(f):
                if c=='BTCUSDT' and float(v)>0: btc[date.fromisoformat(d)]=float(x)
    for c,start in sorted(first.items()):
        for age in (55,60,65,90):
            d=start+timedelta(days=age)
            if d<date(2021,12,1) or d+timedelta(days=5)>=date(2026,12,1): continue
            ratio=btc[d-timedelta(days=1)]/btc[d-timedelta(days=31)]
            if (ratio>1.05 if age==90 else ratio<.95): yield c,str(d),age
if __name__=='__main__':
    with open('jobs.csv','w') as f: csv.writer(f,lineterminator='\n').writerows(jobs(Path(sys.argv[1])))
