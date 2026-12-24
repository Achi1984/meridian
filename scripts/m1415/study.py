"""Fixed matched long events #2411. No portfolio or trading interface."""
from collections import defaultdict
from datetime import datetime, timezone
from statistics import median
from pathlib import Path
from math import isfinite
import calendar,csv,zipfile,sys
from fetch import COINS,MONTHS
from independent.reference import extend

BAR=900000
VARS=('fixed','filter','dynamic','half','filtered_dynamic','filtered_half')


def rows(root,coin,m,kind):
    if m not in MONTHS or coin not in COINS+['BTC']:
        raise ValueError('scope')
    with zipfile.ZipFile(root/f'{coin}USDT-{kind}-{m}.zip') as z:
        for line in z.read(z.namelist()[0]).decode('utf-8-sig').splitlines():
            if line and line[0].isdigit():
                yield line.split(',')


def load(root,c,m):
    year,month=map(int,m.split('-'))
    start=int(datetime(year,month,1,tzinfo=timezone.utc).timestamp()*1000)
    count=calendar.monthrange(year,month)[1]*96
    bars=[]
    for r in rows(root,c,m,'15m'):
        o,h,l,x,v=map(float,r[1:6])
        if (int(r[0])!=start+len(bars)*BAR or not 0<l<=min(o,x)<=max(o,x)<=h
                or not isfinite(h) or not 0<=v<float('inf')):
            raise ValueError('bar')
        bars.append((o,h,l,x,v))
    if len(bars)!=count:
        raise ValueError('incomplete bars')
    rates={}
    if c!='BTC':
        last=None
        for r in rows(root,c,m,'fundingRate'):
            t,interval,rate=int(r[0]),int(r[1]),float(r[2])
            i=(t-start)//BAR
            if (not 0<=i<count or i%4 or i in rates or interval not in (1,2,4,8)
                    or not isfinite(rate) or (last is not None and not 0<i-last<=32)):
                raise ValueError('funding')
            if last is not None and i-last!=4*interval:
                # Missing or ambiguous settlement. Never treat as zero.
                rates[last+4*interval]=None
            rates[i]=rate
            last=i
        if not rates or min(rates)>=32 or count-max(rates)>32:
            raise ValueError('funding edge')
    return start,bars,rates


def net(b,rates,i,n,fee):
    entry=b[i][0]
    exit_price=b[i+n][0]
    if any(rates.get(j,0) is None for j in range(i+1,i+n+1)):
        raise ValueError('ambiguous funding during trade')
    paid=sum(b[j][0]*rates.get(j,0) for j in range(i+1,i+n+1))
    return 1000/entry*(exit_price-entry-paid-fee*(entry+exit_price))


def event(b,btc,rates,i):
    o,h,l,x,v=b[i-1]
    accept=btc[i-1][3]>=btc[i-5][3] and x>l+.25*(h-l)
    longer=b[i+15][3]>max(b[i][0],b[i+11][3])
    if longer!=extend(b[i][0],b[i+15][3],b[i+11][3]):
        raise ValueError('reference mismatch')
    values={}
    for prefix,f in [('',.0007),('stress_',.0014)]:
        a=net(b,rates,i,16,f)
        d=net(b,rates,i,32,f) if longer else a
        half=(a+d)/2
        for key,value in zip(VARS,(a,a*accept,d,half,d*accept,half*accept)):
            values[prefix+key]=value
    return dict(accept=accept,longer=longer,**values)


def scan(root):
    for m in MONTHS:
        start,btc,_=load(root,'BTC',m)
        for c in COINS:
            _,b,r=load(root,c,m)
            i=97
            while i+32<len(b):
                o,h,l,x,v=b[i-1]
                if (h>=1.02*b[i-4][0] and x<o and x<=.995*h
                        and v>=1.5*median(row[4] for row in b[i-97:i-1])):
                    if any(r.get(j,0) is None for j in range(i+1,i+33)):
                        raise ValueError('ambiguous funding in matched window')
                    dt=datetime.fromtimestamp((start+i*BAR)/1000,timezone.utc)
                    yield dict(coin=c,entry=dt.isoformat(),year=m[:4],week=dt.strftime('%G-%V'),
                               **event(b,btc,r,i))
                    i+=32
                else:
                    i+=1


def summarize(data,key):
    by_week=defaultdict(float)
    by_time=defaultdict(float)
    for x in data:
        by_week[x['week']]+=x[key]
        by_time[x['entry']]+=x[key]
    total=peak=dd=0
    for t in sorted(by_time):
        total+=by_time[t]
        peak=max(peak,total)
        dd=max(dd,peak-total)
    return dict(rule=key,n=len(data),trades=sum(x['accept'] if key.startswith('filter') else 1 for x in data),
                net=round(total,2),mean=round(total/len(data),3) if data else None,
                big_loss=sum(x[key]<=-30 for x in data),dd=round(dd,2),
                stress=round(sum(x['stress_'+key] for x in data),2),
                ex5=round(total-sum(sorted(by_week.values(),reverse=True)[:5]),2) if len(by_week)>5 else None)


def report(data):
    for y in ('2025','2026','both'):
        for c in ['all']+COINS:
            subset=[x for x in data if y in ('both',x['year']) and c in ('all',x['coin'])]
            for k in VARS:
                yield dict(period=y,market=c,**summarize(subset,k))


if __name__=='__main__':
    data=list(scan(Path(sys.argv[1])))
    out=list(report(data))
    with open('results.csv','w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=out[0])
        writer.writeheader()
        writer.writerows(out)
