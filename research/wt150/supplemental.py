"""Separate coverage diagnostics. Never overwrite the fixed return series."""
import csv,gzip,json,sys
from io import BytesIO,TextIOWrapper
from hashlib import sha256
from pathlib import Path
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor
from math import isfinite
from extra import DAY,BAR,stamp,index,collect,SHIFT,cascade,flags,_klines
from prints import _read,START
from study120 import emit


def sample(task):
    s,day,kind,targets=task
    date=datetime.fromtimestamp(day/1000,timezone.utc).strftime('%Y/%m/%d')
    url=f'https://datasets.tardis.dev/v1/binance-futures/{kind}/{date}/{s}USDT.csv.gz'
    try:
        raw=_read(url)
        points=sorted(targets)
        selected={}
        with gzip.GzipFile(fileobj=BytesIO(raw)) as stream:
            rows=csv.reader(TextIOWrapper(stream,encoding='utf-8-sig'))
            header=next(rows)
            receive=header.index('local_timestamp')
            clock=header.index('timestamp')
            ticker=header.index('symbol')
            columns=[header.index(x) for x in (['open_interest'] if kind=='derivative_ticker'
                                              else ['bid_price','ask_price'])]
            from bisect import bisect_left
            for row in rows:
                t=max(int(row[receive]),int(row[clock]))
                idx=bisect_left(points,t)
                if idx==len(points):
                    continue
                target=points[idx]
                if target-t>(60000000 if kind=='derivative_ticker' else 1000000):
                    continue
                if row[ticker]!=s+'USDT':
                    raise ValueError('symbol')
                if any(not row[c] for c in columns):
                    continue
                vals=[float(row[c]) for c in columns]
                if all(isfinite(x) and x>0 for x in vals) and vals[0]<=vals[-1]:
                    if target not in selected or selected[target][0]<=t:
                        selected[target]=(t,vals)
        return selected,url,sha256(raw).hexdigest(),None
    except Exception as e:
        return {},url,None,str(e)


def oi(task):
    s,day=task
    _,events,_,_,error=collect._sample(task)
    ks={k+SHIFT:cascade(v) for k,v in events.items() if cascade(v)}
    target=lambda k:(START+k*BAR)*1000
    values,url,digest,problem=sample((s,day,'derivative_ticker',
                                      {target(t) for k in ks for t in (k,k+1)}))
    bars,_,err=_klines(s,day)
    covered=hits=0
    for k,d in ks.items():
        if target(k) in values and target(k+1) in values and k in bars and k+1 in bars:
            covered+=1
            hits+=all(flags(d,*bars[k][4:6],*bars[k+1][4:6],
                            values[target(k)][1][0],values[target(k+1)][1][0]))
    return [s,str(datetime.fromtimestamp(day/1000,timezone.utc).date()),len(ks),covered,hits],url,digest,error or problem or err


def main():
    ledger=json.loads(Path('ledger.json').read_text())
    plan={}
    for x in ledger:
        if x['s']=='ALGO':
            t=START+x['j']*BAR
            plan.setdefault(t//DAY*DAY,{})[(t+1000)*1000]=x
    sources={}
    outcomes=[]
    with ThreadPoolExecutor(4) as pool:
        for row,url,h,e in pool.map(oi,[(s,stamp(2021,m)) for s in ['SOL','ALGO'] for m in range(1,12)]):
            print('ALT150',','.join(map(str,row)),flush=True)
            sources[url]=h or str(e)
        tasks=[('ALGO',day,'quotes',list(p)) for day,p in plan.items()]
        for p,(values,url,h,e) in zip(plan.values(),pool.map(sample,tasks)):
            sources[url]=h or str(e)
            if e:
                print('BOOK150',url,e,flush=True)
            for target,x in p.items():
                bid=ask=age=allowed=None
                if target in values:
                    t,(bid,ask)=values[target]
                    age=target-t
                    allowed=x['limit']<ask if x['d']==1 else x['limit']>bid
                outcomes.append([x['j'],x['hit'] is not None,age,bid,ask,allowed])
    emit('quotes.json',json.dumps(outcomes,separators=(',',':')))
    Path('additional_sources.json').write_text(json.dumps(sources,indent=2))


if __name__=='__main__':
    main()
