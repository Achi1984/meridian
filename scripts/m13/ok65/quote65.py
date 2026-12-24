"""Reconstruct selected historical OKX minute paths. UTC only."""
import sys
sys.path.insert(0,"../ok60")
from fetch60 import month,download,rows
import csv,sys,gzip,json,hashlib
from datetime import datetime,timezone,timedelta
from concurrent.futures import ThreadPoolExecutor

def collect(r):
    inst=r['inst']
    d=datetime.fromisoformat(r['day']).replace(tzinfo=timezone.utc)
    assert '2021-12-01'<=r['day']<='2026-11-25'
    t=int(d.timestamp()*1000)
    out=dict(inst=inst,day=r['day'],first=None,bars={},offset={},rates={},sources={},errors=[])
    for kind in ['candlesticks','fundingrates']:
        shifts=range(-7 if kind=='candlesticks' else 0,6)
        for ym in sorted({(d+timedelta(days=i)).strftime('%Y-%m') for i in shifts}):
            url=month(inst,ym,kind)
            try:
                raw=download(url)
                out['sources'][url]=hashlib.sha256(raw).hexdigest()
                it=rows(raw)
                header=next(it)
                for a in it:
                    if not a: continue
                    assert a[0]==inst
                    ts=int(a[8] if kind=='candlesticks' else a[2])
                    i=(ts-t)//60000
                    if kind=='candlesticks' and float(a[5])>0:
                        out['first']=min(out['first'] or ts,ts)
                    if (-60 if kind=='candlesticks' else 0)<=i<=7200:
                        if kind=='candlesticks': assert (ts-t)%60000==0
                        if kind=='candlesticks':
                            assert i not in out['bars'] and a[9]=='1'
                            out['bars'][i]=[float(a[k]) for k in (1,2,4,5)] + [None if a[7] in ('None','') else float(a[7])]
                        else:
                            assert i not in out['rates']
                            out['rates'][i]=float(a[1])
                            out['offset'][i]=(ts-t)%60000
            except Exception as e:
                out['errors'].append([url,repr(e)])
    return out

if __name__=='__main__':
    i=int(sys.argv[1])
    with open('../ok60/events.csv') as f:
        universe=[r for r in csv.DictReader(f) if r['reason']=='proxy']
    with gzip.open(f'q{i}.gz','wt') as f, ThreadPoolExecutor(3) as pool:
        for record in pool.map(collect,universe[i::4]):
            print(json.dumps(record),file=f)
