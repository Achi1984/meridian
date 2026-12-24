"""Frozen historical filters #2444. Uses only local observations."""
import csv,sys,zipfile
from pathlib import Path
from math import isfinite,fsum
from collections import Counter
from targets70 import ROOT,batches,LATE,write
from run65 import Desk,intervals,ret
from check1470.reference import blocks

RULES=('pause','exhaust','oi','accel','buy','all')


def index_oi(rows):
    index={}
    for c,t,a,b in rows:
        key=(c,int(t))
        if key in index or not 1672531200<=key[1]<1796083200 or key[1]%900:
            raise ValueError('invalid OI key')
        vals=tuple(float(x) if x else None for x in (a,b))
        index[key]=tuple(v if v is not None and isfinite(v) and v>0 else None for v in vals)
    return index


def taker(root,c,m,start,q):
    with zipfile.ZipFile(root/f'{c}USDT-15m-{m}.zip') as z:
        records=z.read(z.namelist()[0]).decode('utf-8-sig').splitlines()
    out=[]
    for line in records:
        if not line or not line[0].isdigit():
            continue
        row=line.split(',')
        v=float(row[10])
        if (int(row[0])!=start+len(out)*900000 or float(row[7])!=q[len(out)]
                or not 0<=v<=float(row[7])+1e-6):
            raise ValueError(('taker',c,m,row[:11]))
        out.append(v)
    if len(out)!=len(q):
        raise ValueError('length')
    return out


def evaluate(b,q,buys,r,i,oi):
    change=ret(b,i)
    high,close=b[i-1][1],b[i-1][3]
    last=max((j for j in r if j<i),default=None)
    funding=r.get(last)
    earlier,later=oi
    known=None not in (funding,earlier,later) and isfinite(funding)
    exhaust=change>=.05 and close<=.99*high
    block=known and later<=earlier and funding>0
    if (exhaust,block)!=blocks(change,high,close,earlier,later,funding):
        raise ValueError('reference mismatch')
    accel=close/b[i-5][3]>b[i-5][3]/b[i-9][3]
    buy=2*fsum(buys[i-4:i])>fsum(q[i-4:i])
    keep=dict(pause=True,exhaust=not exhaust,oi=not block,accel=accel,buy=buy)
    keep['all']=all(keep.values())
    return keep,dict(oi65=earlier,oi5=later,funding=funding,exhaust=int(exhaust),
                     accel=int(accel),buy=int(buy)),known


def replay(roots,basket,index,seen):
    books={(k,f):Desk('pause',f) for k in RULES for f in (7,14)}
    meta={}
    by_month=[]
    entries=[]
    for m,start,b,r,q,events in batches(roots,basket):
        root=roots[3] if basket=='extra' else (roots[int(m in LATE)]
             if (basket=='old')==(m in LATE) else roots[2])
        buys={c:taker(root,c,m,start,q[c]) for c in {coin for row in events.values() for coin in row}}
        n=known=blocked=0
        for i in range(97,len(b['BTC'])):
            row=events.get(i,{})
            filters={}
            for c,x in row.items():
                key=c,x['t']
                if key in seen:
                    raise ValueError('duplicate')
                seen.add(key)
                keep,features,valid=evaluate(b[c],q[c],buys[c],r[c],i,index[key])
                filters[c]=keep
                n+=1
                known+=valid
                blocked+=not keep['oi']
                meta[start,i,c]=dict(basket=basket,coin=c,t=x['t'],**features)
            for (k,f),a in books.items():
                if not row and not a.open:
                    continue
                orders={c:x for c,x in row.items() if filters[c][k]}
                a.step(start,i,b,r,orders,None)
                if (k,f)==('pause',7):
                    for c,p in a.open.items():
                        if p.key[1]==i:
                            meta[p.key]['amount']=p.amount
        if any(a.open for a in books.values()):
            raise ValueError('month boundary')
        by_month.append(dict(basket=basket,month=m,signals=n,known=known,blocked=blocked))
    base=books['pause',7]
    entries=[dict(**meta[key],net=net) for key,net in base.done.items()]
    weekly=[]
    with (ROOT/'m1465/weekly.csv').open() as f:
        for x in csv.DictReader(f):
            if x['basket']!=basket:
                continue
            w=x['week']
            vals={k+str(bp):round(a.weeks.get(w,0),6) for (k,bp),a in books.items()}
            for j in ('pause7','pause14'):
                if float(x[j])!=vals[j]:
                    raise ValueError(('baseline',basket,w,j))
            weekly.append(dict(basket=basket,week=w,**vals))
    summary=[]
    for (k,bp),a in books.items():
        ref=books['pause',bp]
        v=[a.weeks.get(x['week'],0) for x in weekly]
        net=fsum(v)
        if (len(v)!=(101 if basket=='extra' else 206) or abs(net-a.cash+4000)>1e-5
                or abs(net-fsum(a.done.values()))>1e-5):
            raise ValueError('settlement')
        delta=[z-ref.weeks.get(x['week'],0) for z,x in zip(v,weekly)]
        lo,hi=intervals(delta) if bp==7 and k!='pause' else (None,None)
        lost=ref.done.keys()-a.done.keys()
        large=sum(ref.done[t]*1000/meta[t]['amount']>=30 for t in lost) if bp==7 else None
        summary.append(dict(basket=basket,rule=k,bp=bp,trades=len(a.done),net=round(net,2),
            dd_pct=round(a.dd_pct,2),ex5=round(fsum(sorted(v)[:-5]),2),
            missed=len(lost),missed_large=large,added=len(a.done.keys()-ref.done.keys()),
            delta=round(fsum(delta),2),p05=lo,p95=hi))
    split=[]
    for k in ('pause','oi'):
        for bp in (7,14):
            a=books[k,bp]
            for period in ('early','late'):
                pnl=[value for (start,i,c),value in a.done.items() if
                     (start<1735689600000)==(period=='early')]
                if pnl:
                    split.append(dict(basket=basket,rule=k,bp=bp,period=period,
                                      n=len(pnl),net=round(fsum(pnl),2)))
    return summary,weekly,entries,by_month,split


if __name__=='__main__':
    with open('oi.csv') as f:
        index=index_oi(csv.reader(f))
    seen=set()
    runs=[replay(list(map(Path,sys.argv[1:])),basket,index,seen) for basket in ('old','new','extra')]
    if seen!=index.keys():
        raise ValueError('OI scope')
    for j,name in enumerate(('results','weekly','entries','coverage','periods')):
        write(name,[x for run in runs for x in run[j]])
