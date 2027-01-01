from collect import read,DAY
from archive import rows
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import csv,gzip,json,sys
from functools import lru_cache


@lru_cache(maxsize=240)
def flow(c,kind,month):
    if kind=='spot' and c.startswith('1000') and c!='1000SATSUSDT':
        c=c[4:]
    path=f'data/{kind}/monthly/klines/{c}/1d/{c}-1d-{month}.zip'
    try:
        lines=rows(path)
    except Exception as e:
        if getattr(e,'code',0)==404:
            return {}
        raise
    out={}
    for r in csv.reader(lines):
        if not r or not r[0].isdigit():
            continue
        stamp=int(r[0])
        t=stamp//(1000000 if stamp>=10**15 else 1000)
        if t%86400==0 and 0<=float(r[10])<=float(r[7]) and float(r[7])>0:
            out[t]=[float(r[7]),float(r[10])]
    return out


def job(pair):
    c,day=pair
    d=date.fromisoformat(day)
    epoch=date(1970,1,1)
    start=(d-epoch).days*86400
    end=date(2024,1,1) if d.year<2024 else date(2026,12,1)
    limit=96 if d+4*DAY<end else 12
    months=sorted({str(d+i*DAY)[:7] for i in range(-2,limit//24+1)})
    def gather(k):
        a={t:v for m in months for t,v in read(c,k,m,'1h').items()}
        hours=[0,12,limit] if k=='klines' else list(range(limit+1))
        missing={str(d+(h//24)*DAY) for h in hours if start+3600*h not in a}
        for period in missing:
            for t,v in read(c,k,period,'1h').items():
                a.setdefault(t,v)
        return [a.get(start+h*3600) for h in hours]
    rates=sorted([(t-start)//3600,i,v] for m in months for t,(i,v) in read(c,'fundingRate',m).items()
                 if -48*3600<=t-start<=limit*3600)
    flows=[]
    for k in ('spot','futures/um'):
        bars=[flow(c,k,str(d-i*DAY)[:7]).get(start-i*86400) for i in (3,2)]
        flows.append([sum(x) for x in zip(*bars)] if all(bars) else None)
    return json.dumps([day,c,flows,gather('klines'),gather('markPriceKlines'),rates],separators=(',',':'))


if __name__=='__main__':
    i=int(sys.argv[1])
    with open('signals.csv') as f:
        jobs=sorted((r['coin'],r['day']) for r in csv.DictReader(f))
    with gzip.open(f'pressure{i}.gz','wt') as out,ThreadPoolExecutor(4) as pool:
        for line in pool.map(job,jobs[i::4]):
            print(line,file=out)
