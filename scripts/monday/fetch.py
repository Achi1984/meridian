from collect import read
from datetime import date,timedelta
from concurrent.futures import ThreadPoolExecutor
import gzip,csv,json,sys

DAY=timedelta(days=1)


def monday(d):
    return d.weekday()==0 and d+DAY not in (date(2024,1,1),date(2026,12,1))


def window(job):
    day,c=job
    d=date.fromisoformat(day)
    t=(d-date(1970,1,1)).days*86400
    days=[str(d+i*DAY) for i in (-1,0,1)]
    months=sorted(set(x[:7] for x in days))
    rates=sorted([(s-t)//60,k,v] for m in months for s,(k,v) in read(c,'fundingRate',m).items()
                 if -12*3600<=s-t<=36*3600)
    def values(kind,indices):
        data={s:x for a in days for s,x in read(c,kind,a,'1m').items()}
        if any(t+i*60 not in data for i in indices):
            for m in months:
                for s,x in read(c,kind,m,'1m').items():
                    data.setdefault(s,x)
        return [data.get(t+i*60) for i in indices]
    times=[-120,-60,0,420,480,810,870]
    q=values('klines',times+[i+720 for i in times])
    path=values('markPriceKlines',range(-120,1591))
    return json.dumps([day,c,q,path,rates],separators=(',',':'))


if __name__=='__main__':
    i=int(sys.argv[1])
    with open('plan.csv') as f:
        jobs=sorted({(r['day'],c) for r in csv.DictReader(f) if monday(date.fromisoformat(r['day'])) and int(r['rank'])<=3
                     for c in ('BTCUSDT','ETHUSDT',r['coin'])})
    with gzip.open(f'monday{i}.gz','wt') as out,ThreadPoolExecutor(4) as pool:
        for line in pool.map(window,jobs[i::4]):
            print(line,file=out)
