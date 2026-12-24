"""Contract multiplier and empirical aggregate-volume grid before entry."""
import csv,sys,hashlib
from datetime import datetime,timezone,timedelta
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
sys.path.insert(0,'../ok60')
from fetch60 import month,download,rows
from grid80 import grid

def calc(k):
    coin,d=k
    assert coin.isalnum() and coin.endswith('USDT') and '2021-12-01'<=d<='2026-11-25'
    t=datetime.fromisoformat(d).replace(tzinfo=timezone.utc)
    ts=int(t.timestamp()*1000)
    inst=coin[:-4]+'-USDT-SWAP'
    payload=download(month(inst,t.strftime('%Y-%m'),'candlesticks'))
    bars=rows(payload)
    head=next(bars)
    assert head[5:9]==['vol','vol_ccy','vol_quote','open_time']
    a=[r for r in bars if r and ts-3600000<=int(r[8])<ts and r[0]==inst and r[9]=='1']
    assert len(set(int(r[8]) for r in a))==60
    active=[r for r in a if Decimal(r[5])>0]
    ratios={Decimal(r[6])/Decimal(r[5]) for r in active}
    if len(ratios)!=1 or min(ratios)<=0: raise ValueError(k)
    try: step=grid(r[5] for r in active)
    except ValueError: step=''
    return [coin,d,str(min(ratios)),step,hashlib.sha256(payload).hexdigest()]

if __name__=='__main__':
    jobs=set()
    for b in [10,20]:
        with open(f'../ok70/OKX_both_{b}.csv') as f:
            jobs.update((a['coin'],a['day']) for a in csv.DictReader(f))
    with open('pre.csv','w') as f,ThreadPoolExecutor(4) as pool:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['coin','day','factor','hour_step','sha'])
        w.writerows(pool.map(calc,sorted(jobs)))
