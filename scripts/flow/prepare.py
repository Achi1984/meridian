"""Reduce pinned CI archives to the precise features used for each impulse."""
import csv
import json
from datetime import datetime,timezone
from pathlib import Path
from report import change


def age(row,t):
    return t-int(datetime.fromisoformat(row[0]).replace(tzinfo=timezone.utc).timestamp())


def reduce(r):
    t=r['t']
    side=change(r['change'],0)
    r['oi']=r['book']=r['liq']=None
    r['funding_sign']=-side*change(r['funding'][0][2],0)
    metrics=r.pop('metrics')
    depth=r.pop('bookDepth')
    liquid=r.pop('liquidationSnapshot')
    if metrics and all(metrics[1]):
        i=metrics[0].index('sum_open_interest')
        a,b=[part[0] for part in metrics[1]]
        if 0<age(a,t)<=600 and 0<age(b,t+900)<=600 and a[i] and b[i] and min(float(a[i]),float(b[i]))>0:
            r['oi_values']=[float(a[i]),float(b[i])]
            r['oi']=change(float(b[i]),float(a[i]))
    if depth and all(depth[1]):
        a,b=depth[1]
        if 0<age(a[0],t)<=600 and 0<age(b[0],t+900)<=600:
            before,after=[{float(k[1]):float(k[2]) for k in part} for part in (a,b)]
            common=set(before)&set(after)
            bands=[x for x in common if x>0 and -x in common]
            if bands:
                p=min(bands)
                if min(min(x[-p],x[p]) for x in (before,after))>0:
                    old,new=[(x[-p]-x[p])/(x[-p]+x[p]) for x in (before,after)]
                    r['book_values']=[p,old,new]
                    r['book']=side*change(new,old)
    if liquid:
        i=liquid[0].index('side')
        r['liq']=int(any(x[i]==('BUY' if side>0 else 'SELL') for x in liquid[1]))
    return r


def run():
    with open('calendar.csv') as f:
        dates={r['day'] for r in csv.DictReader(f) if r['kind'] in ('CPI','NFP')}
    tapes=json.loads(Path('liquid.json').read_text())
    for i in range(4):
        audit,raw=json.loads(Path(f'data{i}.json').read_text())
        lines=[]
        for row in raw:
            r=reduce(row)
            r['news']='release' if r['day'] in dates else 'other'
            tape=tapes.get(r['day']+r['coin'])
            if tape and r['liq'] is None:
                side='buy' if r['change']>0 else 'sell'
                r['liq']=int(any(x['side']==side for x in tape['events']))
            lines.append(json.dumps(r,separators=(',',':'))+'\n')
        for part in range(2):
            Path(f'sample{i}{part}.jsonl').write_text(''.join(lines[part::2]))


if __name__=='__main__':
    run()
