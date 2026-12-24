"""Public historical archives only. Closed UTC windows before the frozen D7 entry."""
import csv
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.extend([str(ROOT/'seven'), str(ROOT/'ok60')])
from collect2366 import fetch
from fetch60 import month, download, rows

def universe():
    keys, volumes = set(), {}
    for i in range(7):
        with (ROOT/f'ok85/ledger{i}.csv').open() as f:
            for a in csv.DictReader(f):
                if a['status']=='proxy' and float(a['share'])==.5 and int(a['bp']) in (10,20):
                    keys.add((a['venue'],a['coin'],a['day']))
        with (ROOT/f'ok70/volume{i}.jsonl').open() as f:
            for v,c,d,vol in map(json.loads,f):
                if (v,c,d) in volumes: raise ValueError('duplicate volume')
                volumes[v,c,d] = vol
    if not keys: raise ValueError('empty cohort')
    return [(k,volumes.get(k)) for k in sorted(keys)]

def ok_archive(inst,prior,kind):
    data = rows(download(month(inst,prior[:7],kind)))
    next(data)
    for row in data:
        if not row: continue
        if row[0]!=inst: raise ValueError('instrument mismatch')
        yield row

def collect(job):
    (venue,coin,day),vol = job
    d = date.fromisoformat(day)
    if not ('2021-12-01'<=day<='2026-11-25' and venue in ('OKX','Binance')
            and coin.isalnum() and coin.endswith('USDT')):
        raise ValueError('scope')
    t = (d-date(1970,1,1)).days*86400000
    prior = (d-timedelta(days=1)).isoformat()
    inst = coin[:-4]+'-USDT-SWAP'
    rv = funding = count = None
    errors = []
    try:
        if venue=='Binance':
            data = [(int(r[0]),r[4],r[7]) for r in fetch(coin,prior)
                    if t-3600000<=int(r[0])<t]
        else:
            data = [(int(r[8]),r[4],r[7]) for r in ok_archive(inst,prior,'candlesticks')
                    if t-3600000<=int(r[8])<t and r[9]=='1']
        data.sort()
        if [r[0] for r in data]!=list(range(t-3600000,t,60000)):
            raise ValueError('minute coverage')
        if not vol or len(vol)!=60 or any(not math.isclose(float(r[2]),x,rel_tol=1e-10)
                                            for r,x in zip(data,vol)):
            raise ValueError('volume mismatch')
        prices = [float(r[1]) for r in data]
        if not all(0<x<math.inf for x in prices): raise ValueError('close')
        rv = math.sqrt(math.fsum(math.log(b/a)**2 for a,b in zip(prices,prices[1:])))
    except Exception as e:
        errors.append('rv '+str(e)[:80])
    try:
        if venue=='Binance':
            raw = ((int(r[0]),r[2]) for r in fetch(coin,prior[:7],'fundingRate'))
        else:
            raw = ((int(r[2]),r[1]) for r in ok_archive(inst,prior,'fundingrates'))
        payments = [(ts,Decimal(rate)) for ts,rate in raw if t-86400000<=ts<t]
        if not payments or len({ts for ts,_ in payments})!=len(payments):
            raise ValueError('missing or duplicate payment')
        if not all(rate.is_finite() for _,rate in payments): raise ValueError('rate')
        funding = sum(rate for _,rate in payments)
        count = len(payments)
    except Exception as e:
        errors.append('funding '+str(e)[:80])
    return venue,coin,day,rv,funding,count,' | '.join(errors)

if __name__=='__main__':
    with ThreadPoolExecutor(6) as pool, (HERE/'pre95.csv').open('w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['venue','coin','day','rv','funding','count','error'])
        writer.writerows(pool.map(collect,universe()))
