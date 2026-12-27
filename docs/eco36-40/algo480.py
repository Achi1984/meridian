"""ECO38 · ALGO 480. Frozen jobs, no substitutions for absent books.
Local files only. Rebuild segments from existing December .tar.gz files
using --build RAW NEW_FOLDER. No network access or live orders.
"""
from pathlib import Path
import sys,json
from decimal import Decimal as D
from collections import defaultdict
from datetime import datetime
from concurrent.futures import ProcessPoolExecutor
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'end35'))
import verify35 as v
import analysis35 as a
import extract35 as ex
import independent35 as ind
SYMBOL='ALGO-USDT-SWAP'
BRANCH='v12-algo-480'
DEST=BASE/'l240'
LAST='2026-12-27'
MISSING=f'https://static.okx.com/cdn/okx/match/orderbook/pro/L2/400lv/daily/20261227/{SYMBOL}-L2orderbook-400lv-{LAST}.tar.gz'
def journal():
    logs=v.read(BASE/'src/times.tsv','957532c818e82b0a893ee421470c2c3472a77ba0c03c772e7217ceb1bb5f1d43')
    manifest=v.read(BASE/'src/events.tsv','ff65c40a169ba028a589d703837f12e61cfdd9adcd80511be2f186ae9a060d74')
    times={run:v.stamp(t) for run,job,t,cmd in map(str.split,logs.splitlines()) if cmd=='scripts/basket96/run96.py'}
    pairs=defaultdict(dict)
    for branch,_,file,digest in map(str.split,manifest.splitlines()):
        if branch!=BRANCH: continue
        events=json.loads(v.read(BASE/'input'/branch/'events'/file,digest,True),parse_float=D)
        for e in events:
            if e['action']=='comparison':continue
            t=times.pop(file.split('-')[0])
            pairs[e['at']][e['action']]=(t,e)
    v.check(not times and len(pairs)==3)
    records=[]
    for n,(start,p) in enumerate(sorted(pairs.items()),1):
        (ti,i),(to,o)=p['entry'],p['exit']
        v.check(start<a.stamp(ti)<o['exit_time']<a.stamp(to) and o['exit_time']==start+28800000)
        v.check(o['qty']==i['qty'] and i['entry']==o['entry'])
        v.check(abs(i['qty']*(o['price']-i['entry'])-i['entry_fee']-o['exit_fee']-o['funding']-o['net'])<D('1e-8'))
        records.append(dict(n=n,start=v.stamp(start),entry=ti,exit=to,qty=i['qty'],model=o['net'],funding=o['funding']))
    return records

def build(raw,dest):
    dest.mkdir(exist_ok=True)
    byday=defaultdict(dict)
    for r in journal():
        for leg in ('entry','exit'):
            t=r[leg]
            if t[:10]==LAST:continue
            incoming=leg=='entry'
            byday[t[:10]][a.stamp(t)]=[(int(incoming),str(r['n'])+leg,1 if incoming else -1,int(r['qty']/10),10)]
    with ProcessPoolExecutor(4) as p:
        segments=list(p.map(ex.process,[(raw,dest,SYMBOL,date,list(ts)) for date,ts in byday.items()]))
        values={}
        for cash,ties in p.map(ind.one,[(raw,SYMBOL,date,ts) for date,ts in byday.items()]):
            v.check(not ties)
            values.update(cash)
    expected={m['file']:m['sha256'] for m in a.pinned('manifest.json')}
    v.check(all(expected[m['file']]==m['sha256'] for m in segments))
    (dest/'manifest.json').write_text(json.dumps(dict(archives=segments,second=values,missing=dict(url=MISSING,http=404,checked='2026-12-27')),indent=2))
if __name__=='__main__' and sys.argv[1:2]==['--build']:
    build(Path(sys.argv[2]),Path(sys.argv[3]))

def run():
    doc=json.loads(v.read(DEST/'manifest.json','a1242f59336d76f563386729b9b076bfea4e13c15d4633d0860c1df22e2cb17c'),parse_float=D)
    spec=a.pinned('ALGO-spec.json')['data'][0]
    v.check(spec['instId']==SYMBOL and D(spec['ctVal'])==10 and D(spec['lotSz'])==1 and spec['ctValCcy']=='ALGO')
    segments={int(t):s for m in doc['archives'] for t,s in m['segments'].items()}
    book=journal()
    rows=[]
    for r in book:
        contracts=int(r['qty']/10)
        unit=contracts*10
        r.update(proxy=None,stress=None,actual=None)
        legs=[]
        for leg in ('entry','exit'):
            t=a.stamp(r[leg])
            side=dict(n=r['n'],leg=leg,reference=r[leg],contracts=contracts,actual=None)
            rows.append(side)
            if r[leg][:10]==LAST:
                v.check(r['n']==3 and leg=='exit' and t not in segments)
                side.update(status='HTTP_404',value=None,vwap=None)
                continue
            seg=segments.pop(t)
            levels,top,next_ms=a.reconstruct(dict(seg,file=str(DEST/seg['file'])),SYMBOL,t)
            buy=leg=='entry'
            value,count=a.take(levels['asks' if buy else 'bids'],buy,contracts,10)
            other=doc['second'].pop(str(r['n'])+leg)
            fee=value*7/10000
            v.check(abs(other-value)<D('1e-8') and abs(fee-other*D('.0007'))<D('1e-8'))
            mid=sum(top[:2])/2
            impact=(1 if buy else -1)*(value-unit*mid)
            side.update(status='REFERENCE_ONLY',bid=top[0],ask=top[1],age_ms=t-top[-1],next_ms=next_ms-t,
                        levels=count,value=value,vwap=value/unit,fee=fee,impact=impact)
            legs.append(side)
        if len(legs)==2:
            entry,exit=legs
            paid=r['funding']*unit/r['qty']
            fees=entry['fee']+exit['fee']
            r['proxy']=exit['value']-entry['value']-fees-paid
            r['stress']=r['proxy']-fees-max(0,paid)-entry['impact']-exit['impact']
    comparable=[r for r in book if r['proxy'] is not None]
    v.check(not segments and not doc['second'] and len(comparable)==2)
    return dict(model_all=sum(r['model'] for r in book),model=sum(r['model'] for r in comparable),
                proxy=sum(r['proxy'] for r in comparable),stress=sum(r['stress'] for r in comparable),
                n=len(comparable),covered=5,legs=rows,pairs=book,actual=None,state='BLOCKED')

if __name__=='__main__' and len(sys.argv)==1:print(json.dumps(run(),default=str,indent=2))
