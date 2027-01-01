import csv,json,gzip,sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date,datetime,timezone
from functools import lru_cache
from archive import rows,BASE
from datetime import timedelta
DAY=timedelta(days=1)

@lru_cache(maxsize=10)
def read(coin,kind,period,freq=''):
    unit='monthly' if len(period)==7 else 'daily'
    spec=freq or kind
    path=f'{BASE}{unit}/{kind}/{coin}/'+(freq+'/' if freq else '')+f'{coin}-{spec}-{period}.zip'
    try:
        lines=rows(path)
    except Exception as e:
        if getattr(e,'code',0)==404:
            return {}
        raise
    values={}
    for r in csv.reader(lines):
        if not r or not r[0].isdigit():
            continue
        t=int(r[0])//1000
        if kind=='fundingRate':
            values[t]=(int(r[1]),float(r[2]))
        elif float(r[1])>0 and (kind!='klines' or float(r[5])>0):
            values[t]=float(r[1])
    return values

def gather(job):
    coin,day=job
    d=date.fromisoformat(day)
    assert d+5*DAY < (date(2024,1,1) if d.year<2024 else date(2026,12,1))
    start=(d-date(1970,1,1)).days*86400
    months=sorted({str(d+i*DAY)[:7] for i in range(-1,6)})
    def gather_bars(kind):
        values={t:v for m in months for t,v in read(coin,kind,m,'1m').items()}
        missing={str(d+(h//1440)*DAY) for h in range(7201) if start+h*60 not in values}
        for period in missing:
            for t,v in read(coin,kind,period,'1m').items():
                values.setdefault(t,v)
        return [values.get(start+h*60) for h in range(7201)]
    q=gather_bars('klines')
    marks=gather_bars('markPriceKlines')
    rates=sorted([(t-start)//3600,i,v] for m in months for t,(i,v) in read(coin,'fundingRate',m).items()
                 if -8*3600<=t-start<=120*3600)
    return json.dumps([day,coin,q,marks,rates],separators=(',',':'))


if __name__=='__main__':
    with open('entries.csv') as f:
        jobs=sorted({(c,r['day']) for r in csv.DictReader(f) for c in ('ETHUSDT',r['coin'])})
    i=int(sys.argv[1])
    with gzip.open(f'path{i}.gz','wt') as out,ThreadPoolExecutor(4) as pool:
        for line in pool.map(gather,jobs[i::8]):
            print(line,file=out)
