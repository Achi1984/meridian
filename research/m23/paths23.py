"""M23.21–50. Preserve the input population and use completed daily closes only."""
from pathlib import Path
import sys
import math
from hashlib import sha256
import pandas as pd
import numpy as np
import engine,phases185,channel190,short195,risk51
from short125 import DAY,STEP as Q,NAMES,DIGEST

HORIZONS=(1,4,16,48,96)
MODELS=['base','exit4','exit12','partial','scaled','scaled_partial']


def size(prices):
    p=np.asarray(prices,dtype=float)
    if p.shape!=(21,) or min(p)<=0 or not np.isfinite(p).all():
        raise ValueError('history')
    vol=np.std(np.diff(p)/p[:-1],ddof=1)*math.sqrt(365)
    return min(1.,.10/vol) if vol>0 else 0.


def prior(bars,t):
    if t%DAY!=Q:
        raise ValueError('timing')
    return [bars[t-2*Q-i*DAY][3] for i in range(20,-1,-1)]


def path(bars,rates,t,bp):
    if bp not in (7,14) or t+DAY>=risk51.WINDOWS['OKX'][1]:
        raise ValueError('scope')
    x=bars[t][0]
    if x<=0 or bars[t][4]<=0:
        raise ValueError('entry')
    paid=0.
    net=[]
    for i in range(1,97):
        u=t+i*Q
        y=bars[u][0]
        if y<=0 or bars[u][4]<=0:
            raise ValueError(('missing mark',u))
        paid+=y*rates.get(u,0.)
        gross=100*(y-x)/x
        fee=100*(1+y/x)*bp/10000
        funding=-100*paid/x
        net.append(gross+funding-fee)
    return net,gross,fee,funding


def rules(net,w):
    if len(net)!=96 or not np.isfinite(net).all() or not 0<=w<=1:
        raise ValueError('path')
    partial=(net[16]+net[-1])/2 if net[15]>0 else net[-1]
    return dict(base=net[-1],exit4=net[15],exit12=net[47],partial=partial,
                scaled=net[-1]*w,scaled_partial=partial*w)


def run(root,source,out):
    base={era:rows for era,bp,_,rows,_ in engine.inputs(source) if bp==7}
    slow,_=phases185.build(root)
    rows=[]
    for market in ('early','OKX','Binance'):
        digest=sha256()
        if market=='early':
            panel={s:channel190._early(root,s) for s in NAMES}
        elif market=='OKX':
            panel={s:channel190._okx(root,s,digest) for s in NAMES}
            if digest.hexdigest()!=DIGEST:
                raise ValueError('OKX drift')
        else:
            panel={s:short195._binance(root,s) for s in NAMES}
        era='early' if market=='early' else 'OKX'
        a,z=risk51.WINDOWS[era]
        groups={market:base[era]}
        if market=='Binance':
            groups={'reprice':base[era],'Binance':list(pd.read_csv(out/'native.csv')[
                ['entry','exit','r7','r14','symbol']].itertuples(index=False,name=None))}
        for name,events in groups.items():
            previous=a
            for t,end,r7,r14,s in sorted(events):
                if not previous<=t<end<z or end-t!=DAY:
                    raise ValueError('calendar')
                previous=end
                bars,rates=panel[s]
                history=prior(bars,t)
                w=size(history)
                for bp,r in [(7,r7),(14,r14)]:
                    net,gross,fee,funding=path(bars,rates,t,bp)
                    if name!='reprice' and abs(net[-1]-100*r)>1e-6:
                        raise ValueError((name,t,s,r,net[-1]))
                    rows.append(dict(market=name,bp=bp,entry=t,exit=end,symbol=s,
                        phase=slow[t-Q],gross=gross,fee=fee,funding=funding,w=w,
                        high=max(net),low=min(net),**rules(net,w),
                        **{'m'+str(i*15):net[i-1] for i in (*HORIZONS,17)},
                        **{'step'+str(i):v for i,v in enumerate(net)},
                        **{'p'+str(i):p for i,p in enumerate(history)}))
    df=pd.DataFrame(rows)
    if df.duplicated(['market','bp','entry']).any() or len(df)!=1342:
        raise ValueError('coverage')
    df.to_csv(out/'paths.csv',index=False)


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
