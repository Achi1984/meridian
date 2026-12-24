"""M13.53 · reprice all combined standard fills independently from frozen inputs."""
import csv
import gzip
import json
import math
from datetime import date, timedelta
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
EPS=1e-8


def transfers(events, horizon):
    previous=None
    payments={}
    for h,interval,rate,mark in events:
        m=h*60
        if not 0<=m<=horizon:
            continue
        if m==0 and previous is None:
            previous=0
            continue
        if (previous is None or interval not in (1,2,4,8) or h-previous!=interval
                or not mark or mark<=0 or not math.isfinite(mark*rate)):
            raise ValueError('incomplete funding')
        payments[m]=rate*mark
        previous=h
    if previous is None or previous*60!=horizon:
        raise ValueError('funding bounds')
    return payments


def price_path(bars,final,events,size):
    start=bars[0][0]
    target=1.1*start
    units=size/start
    payments=transfers(events,len(bars))
    cut=None
    cause=''
    end=len(bars)
    price=final
    reason='time'
    carry=0.
    for m,b in enumerate(bars,1):
        next_open=bars[m][0] if m<len(bars) else final
        if b[1]>=target*(1-1e-13):
            end=m
            price=max(target,b[0],next_open)
            reason='stop'
            break
        if cut or m==len(bars):
            continue
        carry+=payments.get(m-1,0.)/start
        if carry<=-.005:
            cut,cause=m,'funding'
        elif m>=60 and b[3]/bars[m-60][0]>=1.05:
            prior=math.fsum(v[4] for v in bars[m-30:m-15])
            if prior>0 and math.fsum(v[4] for v in bars[m-15:m])>=2*prior:
                cut,cause=m,'squeeze'
    closed=units/2 if cut else 0.
    first=bars[cut][0] if cut else 0.
    remaining=units-closed
    received=math.fsum(v*(units if not cut or t<=cut else remaining)
                       for t,v in payments.items() if t<=end)
    close_value=first*closed+remaining*price
    fees=.001*(size+close_value)
    loss=close_value-size+fees-received
    planned=.1021*size
    gap=remaining*(price-target)
    reduction=closed*(first-target)
    extra_fee=(close_value-units*target)*.001
    excess=loss-planned
    residual=excess-(gap+reduction+extra_fee-received)
    if not abs(residual)<EPS:
        raise ValueError('unexplained residual')
    return dict(minutes=end,reason=reason,partial=cut,cause=cause,planned=planned,
                net=-loss,fees=fees,funding=received,excess=excess,
                final_vs_stop=gap,partial_vs_stop=reduction,
                extra_fee=extra_fee,funding_cost=-received,residual=residual)


def run():
    parts=[ROOT/f'guard50/fills.part{i:02}' for i in range(14)]
    rows=csv.DictReader(b''.join(p.read_bytes() for p in parts).decode().splitlines())
    selected={}
    days=set()
    for r in rows:
        if (r['mode'],r['scenario'])!=('combined','normal'):
            continue
        key=r['coin'],r['day']
        day=date.fromisoformat(r['day'])
        end=day+timedelta(days=5)
        if (key in selected or day<date(2021,12,1) or end>=date(2026,12,1)
                or r['bp']!='10' or float(r['penalty'])!=0):
            raise ValueError(key)
        selected[key]=r,str(end)
        days.update([key,(r['coin'],str(end))])
    if len(selected)!=128:
        raise ValueError('changed sample')
    daily={}
    funding={}
    for i in range(8):
        with (ROOT/f'days{i}.csv').open() as f:
            for c,d,px,*_ in csv.reader(f):
                if (c,d) in days:
                    daily[c,d]=float(px)
        with (ROOT/f'extra{i}.jsonl').open() as f:
            for c,d,*_,events in map(json.loads,f):
                if (c,d) in selected:
                    funding[c,d]=events
    output=[]
    for i in range(8):
        with gzip.open(ROOT/f'seven/raw{i}.gz','rt') as f:
            for c,d,bars,_,_,err in map(json.loads,f):
                if (c,d) not in selected:
                    continue
                r,end=selected.pop((c,d))
                if err or len(bars)!=7200 or bars[0][0]!=daily[c,d]:
                    raise ValueError('bad path')
                x=price_path(bars,daily[c,end],funding[c,d],float(r['amount']))
                for k in ('planned','net','fees','funding','minutes'):
                    if not math.isclose(x[k],float(r[k]),abs_tol=EPS,rel_tol=0):
                        raise ValueError((c,d,k))
                if (x['reason'],x['cause'],x['partial'])!=(r['reason'],r['cause'],float(r['partial'] or 0) or None):
                    raise ValueError('exit mismatch')
                if x['excess']>EPS:
                    output.append(dict(coin=c,day=d,**x))
    if selected or len(output)!=15:
        raise ValueError('incomplete sample')
    output.sort(key=lambda x:-x['excess'])
    with (HERE/'excess.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=output[0],lineterminator='\n')
        writer.writeheader()
        for row in output:
            writer.writerow({k:f'{v:.10f}' if isinstance(v,float) else v for k,v in row.items()})


if __name__=='__main__':
    run()
