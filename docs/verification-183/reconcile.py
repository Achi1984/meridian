"""Private per-event audit. Only aggregate counts/differences leave the process."""
import csv
import io
import json
import math
from pathlib import Path
import sys
import adapter as a
import reference

def key(r):
    return r['exit'],r['symbol'],r['entry']

def rebuild(events,journal,bp):
    legs={}
    for t,s,x,final,part in events:
        for u,y,f in ([part,final] if part else [final]):
            legs[u,s,t]=(x,y,f)
    out=[]
    for rec in journal:
        u,s,t=key(rec)
        x,y,f=legs.pop((u,s,t))
        q=rec['size']/x
        cost=(x+y)*q*bp/10000
        out.append(dict(entry=t,exit=u,symbol=s,qty=q,price_in=x,price_out=y,
                        fees=cost,funding=f*q,net=rec['pnl']))
    return sorted(out,key=key)

def compare(left,right):
    a.require(len(left)==len(right)>0,'leg count')
    fields=['qty','price_in','price_out','fees','funding','net']
    peaks={k:0. for k in fields}
    for l,r in zip(left,right,strict=True):
        a.require(key(l)==key(r),'event identity')
        for k in fields:
            diff=abs(l[k]-r[k])
            a.require(diff<=1e-8,'leg drift '+k)
            peaks[k]=max(peaks[k],float(diff))
        a.require(abs(l['net']-((l['price_out']-l['price_in'])*l['qty']-
                                  l['fees']-l['funding']))<=1e-8,'identity')
    return peaks

def scores():
    data=a.pinned(a.HERE/'scores195.csv',
        '04c4a292c518f31772775309a63e2be77d5402554e4cb6453cdc817cf29942e1')
    return {(r['venue'],int(r['bp'])):r for r in csv.DictReader(io.StringIO(data.decode()))
            if r['mode']=='183' and (r['venue'],r['period']) in
            [('early','2022-23'),('OKX','2024-26')]}

def run(root,code,check_ledger=None):
    records=[]
    for early in (True,False):
        venue='early' if early else 'OKX'
        events=a.input_events(root,early)
        signals,obs=reference._capture(root,a.HERE/'m19183.py',early,False)
        a.require(signals==[(x[0],x[1]) for x in events],'signal mismatch')
        for bp in (7,14):
            journal,n,c=a.original_ledger(code,events,bp,early)
            rows=rebuild(events,journal,bp)
            diffs=compare(rows,obs[bp])
            net=math.fsum(r['net'] for r in rows)
            expected=scores()[venue,bp]
            keys={(r['entry'],r['symbol']) for r in rows}
            # Explain every suppressed intent using a previously admitted position.
            occupied={}
            for r in rows:
                k=(r['entry'],r['symbol'])
                occupied[k]=max(occupied.get(k,0),r['exit'])
            for t,s in set(signals)-keys:
                a.require(s=='ALGO' and any(v=='ALGO' and u<t<end
                            for (u,v),end in occupied.items()), 'unexplained skip')
            a.require(n==len(keys)==int(expected['n']) and c==int(expected['conflicts']),'count')
            a.require(abs(net-float(expected['net']))<=5e-7,'net drift')
            if check_ledger:
                count,total=check_ledger(rows,bp)
                a.require(count==n and abs(total-net)<=1e-7,'external ledger')
            records.append(dict(window=venue,bp=bp,signals=len(events),entries=n,
                skipped=len(events)-n,legs=len(rows),net=round(net,6),
                max_abs_difference=diffs,extra_ledger_checked=bool(check_ledger)))
    return records

if __name__=='__main__':
    with a.archive(Path(sys.argv[1])) as root:
        print(json.dumps(run(root,Path(sys.argv[2])),indent=2))
