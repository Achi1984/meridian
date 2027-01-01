"""Public archives only. Freeze seven-day windows for the preselected legs."""
from archive import rows, BASE
import csv, json, sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache


@lru_cache(maxsize=240)
def read(symbol,kind,period):
    freq = '1h' if kind in ('klines','markPriceKlines') else ''
    spec = freq or kind
    unit = 'monthly' if len(period)==7 else 'daily'
    path = f'{BASE}{unit}/{kind}/{symbol}/'+(freq+'/' if freq else '')+f'{symbol}-{spec}-{period}.zip'
    try:
        raw = rows(path)
    except Exception as exc:
        if getattr(exc,'code',0)==404:
            return {}
        raise
    if kind=='metrics':
        result = {}
        for r in csv.DictReader(raw):
            if r['create_time']==period+' 23:45:00':
                v = float(r['sum_open_interest'] or 'nan')
                if 0<v<float('inf'):
                    result[period]=v
        return result
    result = {}
    for r in csv.reader(raw):
        if not r or not r[0].isdigit():
            continue
        t = int(r[0])//1000
        assert t%3600==0
        if kind=='fundingRate':
            result[t] = [int(r[1]),float(r[2])]
        elif float(r[1])>0 and (kind!='klines' or float(r[5])>0):
            result[t] = float(r[1])
    return result


def gather(job):
    day,sym,weak = job
    d = date.fromisoformat(day)
    t = (d-date(1970,1,1)).days*86400
    months = sorted({(d+timedelta(days=j)).isoformat()[:7] for j in range(-2,9)})
    months = [m for m in months if m<='2026-11']
    def merge(k):
        return {stamp:x for m in months for stamp,x in read(sym,k,m).items()}
    endpoints = merge('klines')
    marks = merge('markPriceKlines')
    for j in range(8):
        stamp = t+j*86400
        label = (d+timedelta(days=j)).isoformat()
        for k,series in [('klines',endpoints),('markPriceKlines',marks)]:
            if any(stamp+h*3600 not in series for h in range(1 if j==7 else 24)):
                for ts,p in read(sym,k,label).items():
                    series.setdefault(ts,p)
    rates = [[(stamp-t)//3600,*v] for stamp,v in sorted(merge('fundingRate').items())
             if -48*3600<=stamp-t<=180*3600]
    oi = []
    if weak:
        for j in (3,2):
            label = (d-timedelta(days=j)).isoformat()
            oi.append(read(sym,'metrics',label).get(label))
    quotes = [endpoints.get(t+h*3600) for h in range(169)]
    mtm = [marks.get(t+h*3600) for h in range(169)]
    return json.dumps([day,sym,quotes,mtm,rates,oi],separators=(',',':'))


if __name__=='__main__':
    i = int(sys.argv[1])
    jobs = []
    with open('plan.csv') as f:
        for r in csv.DictReader(f):
            for c in [r['weak'],r['strong'],'BTCUSDT','ETHUSDT']:
                jobs.append((r['day'],c,c==r['weak']))
    with ThreadPoolExecutor(5) as pool, open(f'windows{i}.jsonl','w') as f:
        for line in pool.map(gather,sorted(jobs,key=lambda x:(x[1],x[0]))[i::4]):
            print(line,file=f)
