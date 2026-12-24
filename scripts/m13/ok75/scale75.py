"""Estimate base units per contract from the most recent prior trade bar."""
import csv,sys,hashlib,math
from datetime import datetime,timezone,timedelta
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'../ok60')
from fetch60 import month,download,rows

def collect(item):
    (coin,ym),jobs=item
    inst=coin[:-4]+'-USDT-SWAP'
    payload=download(month(inst,ym,'candlesticks'))
    digest=hashlib.sha256(payload).hexdigest()
    bars=rows(payload)
    head=next(bars)
    if head[5:9]!=['vol','vol_ccy','vol_quote','open_time']: raise ValueError(head)
    targets={t-60000 for t,_,_ in jobs}
    factors={}
    for a in bars:
        if not a or int(a[8]) not in targets: continue
        if a[0]!=inst or a[9]!='1' or float(a[5])<=0 or float(a[6])<=0: continue
        avg=float(a[7])/float(a[6])
        if float(a[3])*(1-1e-5)<=avg<=float(a[2])*(1+1e-5):
            factors[int(a[8])]=float(a[6])/float(a[5])
    return [[coin,d,i,factors.get(t-60000),digest] for t,d,i in jobs]

if __name__=='__main__':
    data=defaultdict(list)
    with open('jobs.csv') as f:
        for r in csv.DictReader(f):
            if r['venue']!='OKX': continue
            d=r['day']
            i=int(r['minute'])
            if not ('2021-12-01'<=d<='2026-11-25' and 1<=i<=7200): raise ValueError('scope')
            t=datetime.fromisoformat(d).replace(tzinfo=timezone.utc)+timedelta(minutes=i)
            data[r['coin'],(t-timedelta(minutes=1)).strftime('%Y-%m')].append((int(t.timestamp()*1000),d,i))
    with open('scale.csv','w') as f,ThreadPoolExecutor(4) as pool:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['coin','day','minute','factor','sha'])
        for group in pool.map(collect,sorted(data.items())): w.writerows(group)
