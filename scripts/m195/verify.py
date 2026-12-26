"""Reconcile signal definitions with Claude #2626 and settlement with #2609."""
from study import *
def verify(root,paths,out):
    guard()
    from scripts.m195_reference.reference import independent
    from scripts.m19_reference.reference import settle as ref
    bars,r,_=load(root)
    data,_=read(root,paths)
    for t,(d,b) in data.items():
        check=independent(b,bars[(t-START)//STEP-1])
        for k,v in check.items():
            if d[k]!=v: raise ValueError((t,k,d[k],v))
    with (out/'journal.csv').open() as f:
        trades=list(csv.DictReader(f))
    with (out/'accounts.csv').open() as f:
        accounts={x['id']:x for x in csv.DictReader(f)}
    for row in trades:
        cfg=accounts[row['id']]
        t=int(row['signal'])
        d,b=data[t]
        fills=orders(d,b,cfg['variant'],int(cfg['lag']))
        ex=int(row['exit'])
        due=[(y['time'],y['open'],r[y['time']]) for y in b if y['time'] in r and y['time']<=ex]
        nominal=float(row['notional'])/sum(w for _,_,w in fills)
        check=[ref(int(row['side']),nominal*w/px,t+m*M,ex,px,b[int(cfg['end'])]['open'],due,int(cfg['bps'])) for m,px,w in fills]
        for j,k in enumerate(('gross','fees','funding','net')):
            if abs(sum(x[j] for x in check)-float(row[k]))>1e-8:raise ValueError((row,k))
    print(len(data),'signals',len(trades),'trades')
if __name__=='__main__':verify(*map(Path,sys.argv[1:]))
