import csv,json,gzip,sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date,datetime,timezone
from functools import lru_cache
from archive import rows,BASE
from select30 import DAY

@lru_cache(maxsize=256)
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
    if kind=='metrics':
        values={}
        for r in csv.DictReader(lines):
            if r['create_time'].endswith(':45:00'):
                v=float(r['sum_open_interest'] or 'nan')
                if 0<v<float('inf'):
                    values[int(datetime.fromisoformat(r['create_time']).replace(tzinfo=timezone.utc).timestamp())]=v
        return values
    values={}
    for r in csv.reader(lines):
        if not r or not r[0].isdigit():
            continue
        t=int(r[0])//1000
        if kind=='fundingRate':
            values[t]=(int(r[1]),float(r[2]))
        elif float(r[1])>0 and (kind!='klines' or float(r[5])>0):
            values[t]=[float(r[1]),float(r[7])] if kind=='klines' else float(r[1])
    return values

def gather(job):
    coin,day=job
    d=date.fromisoformat(day)
    assert d+5*DAY < (date(2024,1,1) if d.year<2024 else date(2026,12,1))
    start=(d-date(1970,1,1)).days*86400
    months=sorted({str(d+i*DAY)[:7] for i in range(-1,6)})
    def gather_bars(kind):
        values={t:v for m in months for t,v in read(coin,kind,m,'1h').items()}
        missing={str(d+(h//24)*DAY) for h in range(121) if start+h*3600 not in values}
        for period in missing:
            for t,v in read(coin,kind,period,'1h').items():
                values.setdefault(t,v)
        return [values.get(start+h*3600) for h in range(121)]
    q=gather_bars('klines')
    marks=gather_bars('markPriceKlines')
    rates=sorted([(t-start)//3600,i,v] for m in months for t,(i,v) in read(coin,'fundingRate',m).items()
                 if -8*3600<=t-start<=120*3600)
    oi=[] if coin=='ETHUSDT' else [read(coin,'metrics',str(d+((h-1)//24)*DAY)).get(start+h*3600-900) for h in range(1,121)]
    return json.dumps([day,coin,q,marks,rates,oi],separators=(',',':'))


if __name__=='__main__':
    with open('entries.csv') as f:
        jobs=sorted({(c,r['day']) for r in csv.DictReader(f) for c in ('ETHUSDT',r['coin'])})
    i=int(sys.argv[1])
    with gzip.open(f'weekexit{i}.gz','wt') as out,ThreadPoolExecutor(4) as pool:
        for line in pool.map(gather,jobs[i::4]):
            print(line,file=out)
