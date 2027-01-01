"""Frozen WT180 selection. Diagnostics only, all timestamps UTC ms."""
import sys,json,hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
from datetime import datetime,timezone
from io import BytesIO
from zipfile import ZipFile
from decimal import Decimal
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'wt180'))
from run import select,book,emit,BAR
from prints import _read
DAY=86400000
def source():
    path=Path(__file__).resolve().parents[1]/'wt180/SOL.json'
    assert hashlib.sha256(path.read_bytes()).hexdigest()=='28e14b8713ee08e6c0ba0689bce9fc3ce530e6a46930b2cfea69afa18a913066'
    return json.loads(path.read_text())[1]

def contact(p,d,prints):
    p=Decimal(str(p))
    for i,(t,v) in enumerate(prints):
        move=(Decimal(str(v))-p)*d
        if move<=-p*Decimal('.015') or move>=p*Decimal('.025'):
            j=next((k for k in range(i+1,len(prints)) if prints[k][0]>=t+1000),None)
            return i,'sl' if move<0 else 'tp',j

def reduce_bar(r,prints):
    inside=[x for x in prints if x[0]<r['exit']+BAR]
    hit=contact(r['p'],r['d'],inside)
    result={'t':r['t'],'count':len(inside)}
    if not hit:return result
    i,status,_=hit
    j=next((k for k in range(i+1,len(prints)) if prints[k][0]>=prints[i][0]+1000),None)
    keep={i}
    if i:
        for f in (min,max):
            keep.add(f(range(i),key=lambda k:prints[k][1]))
    if j is not None:keep.update([j-1,j])
    elif len(prints)>i+1:keep.add(len(prints)-1)
    return dict(result,status=status,i=i,j=j,evidence=[[k,*prints[k]] for k in sorted(keep)])

def fetch(task):
    day,rows=task
    date=datetime.fromtimestamp(day*86400,timezone.utc).date()
    url=f'https://data.binance.vision/data/futures/um/daily/trades/SOLUSDT/SOLUSDT-trades-{date}.zip'
    try:
        sha=_read(url+'.CHECKSUM').decode().split()[0].lower()
        raw=_read(url)
        if hashlib.sha256(raw).hexdigest()!=sha:raise ValueError('checksum')
        tape={r['exit']:[] for r in rows}
        with ZipFile(BytesIO(raw)) as z:
            member,=z.infolist()
            if member.file_size>2_500_000_000:raise ValueError('size')
            with z.open(member) as f:
                last=-1
                for n,line in enumerate(f):
                    if not n and line.lower().startswith(b'id,'):continue
                    a=line.split(b',',5)
                    ts=int(a[4])
                    if ts>=10**15:ts//=1000
                    if ts//DAY!=day or ts<last:raise ValueError('grid')
                    last=ts
                    b=ts-ts%BAR
                    for start in (b,b-BAR):
                        if start in tape and ts<start+BAR+60000:
                            price=float(a[1])
                            if not 0<price<float('inf') or not float(a[2])>0:raise ValueError('invalid')
                            tape[start].append((ts,price))
        return str(date),sha,[reduce_bar(r,tape[r['exit']]) for r in rows]
    except Exception as exc:
        return str(date),repr(exc),[]

def main(part):
    days=defaultdict(list)
    equity=150
    sizes={}
    for r in select(source()):
        sizes[r['t']]=(-r['d'],equity*2/3/r['p'])
        equity*=1+r['r']
        day=r['exit']//DAY
        if day%4==part:days[day].append(r)
    results=[]
    with ThreadPoolExecutor(3) as pool:
        for date,digest,rows in pool.map(fetch,days.items()):
            print('EXIT210',date,digest,len(rows),flush=True)
            results.append([date,digest,rows])
    found=[x for _,_,batch in results for x in batch if 'i' in x]
    targets=[(next(t for k,t,p in x['evidence'] if k==x['i'])+1000,*sizes[x['t']]) for x in found]
    for x,b in zip(found,book.check(targets)):x['book']=b
    emit(f'exit{part}.json',json.dumps(results,separators=(',',':')))
if __name__=='__main__':main(int(sys.argv[1]))
