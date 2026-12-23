"""Public historical data only, no trading credentials."""
import csv,io,sys,json,time,zipfile,urllib.request,urllib.parse,gzip
from datetime import date,timedelta
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

@lru_cache(maxsize=64)
def fetch(c,d,kind='klines'):
    unit='daily' if len(d)==10 else 'monthly'
    frame={'metrics':'','klines':'1m','fundingRate':'','markPriceKlines':'1h'}[kind]
    name=f'{unit}/{kind}/{c}/'+(frame+'/' if frame else '')+f'{c}-{frame or kind}-{d}.zip'
    for attempt in range(4):
        try:
            url='https://data.binance.vision/data/futures/um/'+urllib.parse.quote(name)
            with urllib.request.urlopen(url,timeout=18) as res:
                z=zipfile.ZipFile(io.BytesIO(res.read()))
            lines=z.read(z.namelist()[0]).decode('utf-8-sig').splitlines()
            if kind=='metrics': return [(r['create_time'],r['sum_open_interest']) for r in csv.DictReader(lines)]
            return [r for r in csv.reader(lines) if r and r[0].isdigit()]
        except Exception as exc:
            if getattr(exc,'code',0)==404 or attempt==3: raise
            time.sleep(2**attempt)

def extract(row):
    from datetime import datetime
    c,d,age=row
    day=date.fromisoformat(d)
    assert c.endswith('USDT') and '/' not in c and day+timedelta(days=5)<date(2026,12,1)
    start=(day-date(1970,1,1)).days*86400
    days=[str(day+timedelta(days=i)) for i in range(6)]
    data=dict(coin=c,day=d,age=int(age),oi={},errors=[])
    if age=='60':
        for i,t in enumerate(days[:5]):
            try:
                for stamp,v in fetch(c,t,'metrics'):
                    x=datetime.fromisoformat(stamp)
                    if x.date()==day+timedelta(days=i) and not x.second and x.minute%5==0 and v and float(v)>0:
                        data['oi'][i*1440+x.hour*60+x.minute]=float(v)
            except Exception as e: data['errors'].append(str(e)[:100])
        return data
    try:
        bars=[]
        for t in days[:5]:
            try: bars.extend(fetch(c,t))
            except Exception as exc:
                data['errors'].append(repr(exc)[:100])
                break
        assert all(int(r[0])==start*1000+60000*i for i,r in enumerate(bars))
        months=sorted({x[:7] for x in days})
        def monthly(k):
            out={}
            for m in sorted(months):
                try:
                    out.update({int(r[0])//1000:r for r in fetch(c,m,k)
                                if start<=int(r[0])//1000<=start+432000})
                except Exception as exc: data['errors'].append(repr(exc)[:100])
            return out
        rates=monthly('fundingRate')
        marks=monthly('markPriceKlines')
        data['rates']=[[(t-start)//60,int(r[1]),float(r[2]),float(marks[t][1]) if t in marks else None] for t,r in sorted(rates.items())]
        data['bars']=[[float(r[k]) for k in (1,2,3,4)] for r in bars]
    except Exception as e: data['errors'].append(repr(e)[:100])
    return data

if __name__=='__main__':
    i=int(sys.argv[1])
    batch=sys.argv[2]
    assert 0<=i<8 and batch in ('prices','oi','extra')
    def include(r):
        if batch=='oi': return r[2]=='60'
        if batch=='extra': return r[2]!='60' and r[0] in ('BNXUSDT','币安人生USDT','OPGUSDT','ANCUSDT')
        return True
    suffix={'prices':'','oi':'_oi','extra':'_extra'}[batch]
    with open('jobs.csv') as f: jobs=[r for r in csv.reader(f) if include(r)][i::8]
    with ThreadPoolExecutor(5) as pool,gzip.open(f'neighbor{suffix}{i}.gz','wt',compresslevel=3) as out:
        for r in pool.map(extract,jobs): print(json.dumps(r,separators=(',',':')),file=out)
