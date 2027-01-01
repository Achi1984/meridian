import csv,json,gzip,sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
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
        for r in csv.DictReader(lines):
            if r['create_time']==period+' 23:45:00':
                v=float(r['sum_open_interest'] or 'nan')
                return {'oi':v} if 0<v<float('inf') else {}
        return {}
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
    start=(d-date(1970,1,1)).days*86400
    qs=read(coin,'klines',day,'1h')
    prices=[qs.get(start+i*3600) for i in (0,12)]
    def marks(freq,step):
        v=read(coin,'markPriceKlines',day,freq)
        return [v.get(start+i*60) for i in range(0,721,step)]
    path=marks('1m',1)
    if not all(path):
        path=marks('1h',60)
    rates=[]
    for month in sorted({day[:7],str(d-2*DAY)[:7]}):
        for t,(interval,v) in read(coin,'fundingRate',month).items():
            if -48*3600<=t-start<=12*3600:
                assert (t-start)%3600==0
                rates.append([(t-start)//3600,interval,v])
    oi=[] if coin=='ETHUSDT' else [read(coin,'metrics',str(d-i*DAY)).get('oi') for i in (3,2)]
    return json.dumps([day,coin,prices,path,sorted(rates),oi],separators=(',',':'),allow_nan=False)

if __name__=='__main__':
    i=int(sys.argv[1])
    with open('plan.csv') as f:
        jobs=sorted({(c,r['day']) for r in csv.DictReader(f) for c in (r['coin'],'ETHUSDT')})
    n=(len(jobs)+7)//8
    with gzip.open(f'legs{i}.gz','wt') as out,ThreadPoolExecutor(5) as pool:
        for j,line in enumerate(pool.map(gather,jobs[n*i:n*(i+1)])):
            print(line,file=out)
            if j%200==0:
                print(i,j,flush=True)
