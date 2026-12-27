"""Fixed historical entry features. Candles are keyed by UTC open."""
from pathlib import Path
from statistics import median
from hashlib import sha256
import sys
import math
import pandas as pd
import engine,risk51,channel190
from short125 import NAMES,STEP as Q,DAY,DIGEST


def features(bars,t,symbol,audit=None):
    if t%Q:
        raise ValueError('grid')
    window=[bars[symbol].get(u) for u in range(t-97*Q,t,Q)]
    if not all(window):
        raise ValueError('missing bar')
    high=[x[1] for x in window]
    close=[x[3] for x in window]
    vol=[x[4] for x in window]
    prior=max(high[-21:-1])
    fail=int(high[-1]>prior>=close[-1])
    tired=int(close[-97]<close[-1]<=close[-5])
    if audit:
        audit('flags',(bool(fail),bool(tired)),high,close)
    returns=[]
    for s in NAMES:
        a,b=bars[s][t-97*Q],bars[s][t-Q]
        if min(a[4],b[4])<=0:
            returns=[]
            break
        returns.append(100*(b[3]/a[3]-1))
    v=median(vol[:-1])
    ok=min(vol[-1],vol[-5],vol[0])>0
    day=100*(close[-1]/close[0]-1)
    return dict(failed=fail if min(vol[-21:])>0 else None,tired=tired if ok else None,
        day_pct=day if ok else None,hour_pct=100*(close[-1]/close[-5]-1) if ok else None,
        breadth_pct=100*sum(r>0 for r in returns)/len(returns) if returns else None,
        relative_pp=day-median(returns) if returns else None,
        volume_ratio=vol[-1]/v if v>0 and vol[-1]>0 else None)


def result(bars,rates,t,end,bp,side,audit=None):
    if not t<end<risk51.WINDOWS['OKX'][1] or side not in (-1,1) or bp not in (7,14):
        raise ValueError('contract')
    if min(bars[t][4],bars[end][4])<=0:
        raise ValueError('no volume')
    p,q=bars[t][0],bars[end][0]
    funding=math.fsum(bars[u][0]*rates[u] for u in range(t+Q,end+Q,Q) if u in rates)
    gross=side*100*(q/p-1)
    credit=-side*100*funding/p
    cost=(1+q/p)*bp/100
    net=gross+credit-cost
    if audit:
        audit('net',net,p,q,funding,bp,side)
    return net,gross,credit,cost


def run(root,source,out,audit=None):
    cases=engine.inputs(source)
    rows=[]
    for era in ('early','OKX'):
        digest=sha256()
        bars,rates={},{}
        for s in NAMES:
            bars[s],rates[s]=(channel190._early(root,s) if era=='early' else channel190._okx(root,s,digest))
        if era=='OKX' and digest.hexdigest()!=DIGEST:
            raise ValueError('archive')
        a,z=risk51.WINDOWS[era]
        for label,bp,_,signals,_ in cases:
            if label!=era:
                continue
            for t,end,r7,r14,s in signals:
                if not a<=t<end<z or end-t!=DAY:
                    raise ValueError('window')
                f=features(bars,t,s,audit)
                net,gross,credit,cost=result(bars[s],rates[s],t,end,bp,1,audit)
                if abs(net-100*(r7 if bp==7 else r14))>1e-6:
                    raise ValueError(('prior net',era,t,s,net,r7,r14))
                delay=result(bars[s],rates[s],t+Q,end,bp,1,audit)[0]
                short=result(bars[s],rates[s],t,end,bp,-1,audit)[0]
                rows.append(dict(era=era,bp=bp,entry=t,exit=end,symbol=s,base=net,delay=delay,
                                 short=short,gross=gross,funding=credit,fee=cost,**f))
    df=pd.DataFrame(rows)
    if len(df)!=644 or df.duplicated(['era','bp','entry']).any():
        raise ValueError('population')
    df.to_csv(out/'rotation_rows.csv',index=False)


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
