"""Public historical data. No order APIs."""
import csv,sys,gzip,json,hashlib,math
from datetime import date,timedelta
from concurrent.futures import ThreadPoolExecutor
sys.path.extend(['../ok60','../seven'])
from fetch60 import month,download,rows
from collect2366 import fetch

def load(job):
    v,c,d=job
    day=date.fromisoformat(d)
    if not '2021-12-01'<=d<='2026-11-25' or not c.isalnum() or not c.endswith('USDT'): raise ValueError(job)
    end=day+timedelta(days=5)
    ts=(day-date(1970,1,1)).days*86400000
    next_ts=ts+7201*60000
    a=dict(venue=v,coin=c,day=d,vol=[],open_next=None,error='')
    if v=='Binance':
        try:
            prev=fetch(c,str(day-timedelta(days=1)))[-60:]
            if len(prev)!=60 or any(int(r[0])!=ts+(j-60)*60000 for j,r in enumerate(prev)):
                raise ValueError('prior gap')
            a['vol']=[float(r[7]) for r in prev]
        except Exception as e: a['error']+=repr(e)
    try:
        if v=='Binance':
            x,=[float(r[1]) for r in fetch(c,str(end)) if int(r[0])==next_ts]
        else:
            inst=c[:-4]+'-USDT-SWAP'
            raw=download(month(inst,str(end)[:7],'candlesticks'))
            a['sha']=hashlib.sha256(raw).hexdigest()
            it=rows(raw)
            next(it)
            x,=[float(r[1]) for r in it if r and r[0]==inst and int(r[8])==next_ts and r[9]=='1' and float(r[5])>0]
        if not 0<x<math.inf: raise ValueError('price')
        a['open_next']=x
    except Exception as e: a['error']+=repr(e)
    return a

if __name__=='__main__':
    i=int(sys.argv[1])
    with open('../seven/jobs.csv') as f: jobs=[('Binance',c,d) for c,d,_ in csv.reader(f)]
    with open('../ok60/events.csv') as f:
        jobs.extend(('OKX',r['inst'].replace('-USDT-SWAP','USDT'),r['day']) for r in csv.DictReader(f) if r['reason']=='proxy')
    with gzip.open(f'inputs{i}.gz','wt') as out, ThreadPoolExecutor(4) as pool:
        for record in pool.map(load,jobs[i::4]): print(json.dumps(record),file=out)
