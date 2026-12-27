"""ECO42. Separate tape and depth audit. Offline and diagnostic only.
Usage: python -B independent42.py FOLDER_WITH_ORIGINAL_DAILY_TARBALLS
One WLD per contract. No arrival time or execution is implied.
"""
import json,sys,zipfile,tarfile,gzip
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime,timezone,timedelta
from decimal import Decimal as D
from pathlib import Path
from hashlib import sha256
BASE=Path(__file__).resolve().parents[1]
SYM='WLD-USDT-SWAP'
def check(condition):
    if not condition:raise ValueError('inconsistent WLD evidence')
def date(t,h=0):
    return datetime.fromtimestamp(t/1000,timezone(timedelta(hours=h))).date().isoformat()
def first_hits(folder=BASE):
    buf=(folder/'input/wld.json').read_bytes()
    check(sha256(buf).hexdigest()=='ae9f62e5448d3a51b3284f0caafb8680131c052eaae8bcfd61b241240dab1a0e')
    journal=json.loads(buf,parse_float=D)
    check(journal['instrument']==SYM and journal['rules']['stop_pct']==2)
    work=defaultdict(dict)
    for n,r in enumerate(journal['accounts']['baseline']['ledger'],1):
        if r['reason']!='stop':continue
        t=r['exit_bar_ms']
        day=date(t,8)
        check(t%1800000==0 and day.startswith('2026-12-') and t not in work[day])
        work[day][t]=(n,r['side'],r['entry_fill'])
    hits={}
    for day,intervals in work.items():
        name=SYM+'-trades-'+day
        with zipfile.ZipFile(folder/'tape40'/(name+'.zip')) as z:
            csv=z.read(name+'.csv').splitlines()
        check(csv[0].startswith(b'instrument_name,trade_id,side,price,size,created_time'))
        for line in csv[1:]:
            fields=line.split(b',')
            tick=int(fields[5])
            target=intervals.get(tick//1800000*1800000)
            if not target:continue
            check(fields[0]==SYM.encode())
            n,side,opening=target
            trade=D(fields[3].decode())
            if side*(trade-opening)<=-opening/50 and (n not in hits or tick<hits[n][0]):
                hits[n]=(tick,side,int(100/opening))
    check(len(hits)==11)
    return hits

def price(lines,touch,side,qty):
    bids,asks={},{}
    for raw in lines:
        msg=json.loads(raw)
        check(msg['instId']==SYM)
        for label,levels in [('bids',bids),('asks',asks)]:
            for p,size,_ in msg[label]:
                value=D(size)
                check(value>=0 and D(p)>0)
                if value:levels[D(p)]=value
                else:levels.pop(D(p),None)
    check(max(bids)<min(asks))
    levels=asks if side==-1 else bids
    total=0
    cash=D(0)
    for p in sorted(levels,reverse=side==1):
        count=min(qty-total,levels[p])
        cash+=count*p
        total+=count
        if total==qty:break
    check(total==qty)
    return dict(touch=touch,after=int(msg['ts']),value=float(cash),qty=qty,
                bid=float(max(bids)),ask=float(min(asks)))

def scan(task):
    path,day,scheduled=task
    stem=SYM+'-L2orderbook-400lv-'+day
    pending=sorted(scheduled,reverse=True)
    records={}
    prev=0
    lines=[]
    with gzip.open(path/(stem+'.tar.gz'),'rb') as raw,tarfile.open(fileobj=raw,mode='r:') as tar:
        f=tar.next()
        check(f.isfile() and f.name==stem+'.data')
        stream=tar.extractfile(f)
        while pending:
            line=stream.readline()
            check(line)
            header=line[:100]
            pos=header.index(b'"ts":"')+6
            tick=int(header[pos:pos+13])
            check(prev<=tick)
            while pending and tick>prev>pending[-1][0]:
                hit,n,side,qty=pending.pop()
                records[str(n)]=price(lines,hit,side,qty)
            if b'"action":"snapshot"' in header:lines=[]
            else:check(b'"action":"update"' in header)
            lines.append(line)
            prev=tick
    return records

def run(folder):
    bydate=defaultdict(list)
    for n,(hit,side,qty) in first_hits().items():
        bydate[date(hit)].append((hit,n,side,qty))
    out={}
    with ProcessPoolExecutor(max_workers=4) as pool:
        for report in pool.map(scan,[(Path(folder),d,items) for d,items in bydate.items()]):
            out.update(report)
    check(len(out)==11 and all(v['after']>v['touch'] for v in out.values()))
    return out
if __name__=='__main__':
    print(json.dumps(run(sys.argv[1]),sort_keys=True,indent=2))
