"""One fixed observation window per quarter. Public USD-M archives."""
import csv,sys,gzip,json
from statistics import median
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from archive import rows,BASE
from functools import lru_cache

@lru_cache(maxsize=12)
def read(c,kind,period):
    freq='15m' if kind=='klines' else ''
    unit='monthly' if len(period)==7 else 'daily'
    path=f'{BASE}{unit}/{kind}/{c}/'+(freq+'/' if freq else '')+f'{c}-{freq or kind}-{period}.zip'
    try: content=rows(path)
    except Exception as e:
        if getattr(e,'code',None)==404:return {}
        raise
    d={}
    if kind=='metrics':
        for r in csv.DictReader(content):
            if r['sum_open_interest'] and float(r['sum_open_interest'])>0:
                d[int(datetime.fromisoformat(r['create_time']).replace(tzinfo=timezone.utc).timestamp())]=float(r['sum_open_interest'])
    else:
        for r in csv.reader(content):
            if r and r[0].isdigit():
                t=int(r[0])//1000
                if freq:
                    if float(r[5])>0:d[t]=[float(r[i]) for i in [1,2,4,5]]
                else:d[t]=[int(r[1]),float(r[2])]
    return d

def signal(b):
    o,h,x,v=b[-1]
    return h>=1.02*b[-4][0] and x<o and x<=.995*h and v>=1.5*median(i[3] for i in b[:-1])

def gather(job):
    month,k,c=job
    a=int(datetime.fromisoformat(month+'-03').replace(tzinfo=timezone.utc).timestamp())
    q=read(c,'klines',month)
    out=dict(month=month,rank=k,coin=c)
    for t in range(a,a+7*86400,900):
        b=[q.get(i) for i in range(t-97*900,t,900)]
        if not all(b):return dict(out,status='lookback')
        if not signal(b):continue
        prices=[q.get(i) for i in range(t,t+17*900,900)]
        if not all(prices):return dict(out,status='execution')
        btc=read('BTCUSDT','klines',month)
        rel=[btc.get(t-i*900) for i in (97,1)]
        def oi(i):
            d=datetime.fromtimestamp(i,timezone.utc).date().isoformat()
            return read(c,'metrics',d).get(i)
        events=read(c,'fundingRate',month)
        return dict(out,status='signal',t=t,b=b,p=[r[0] for r in prices],
                    btc=[r[2] if r else None for r in rel],oi=[oi(t-4500),oi(t-900)],
                    rates=sorted([u,*v] for u,v in events.items() if t-9*3600<=u<=t+13*3600))
    return dict(out,status='none')
if __name__=='__main__':
    i=int(sys.argv[1])
    with open('months.csv') as f:
        jobs=[(m,k,c) for m,*coins in csv.reader(f) for k,c in enumerate(coins,1)]
    with ThreadPoolExecutor(4) as pool,gzip.open(f'quarter{i}.gz','wt') as out:
        for r in pool.map(gather,jobs[i::8]): print(json.dumps(r,separators=(',',':'),allow_nan=False),file=out)
