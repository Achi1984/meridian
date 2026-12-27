"""M23.51–70. All timing in 15-minute steps. Frozen protocol #3015."""
from pathlib import Path
from hashlib import sha256
from math import fsum
import sys
import pandas as pd
import numpy as np
import engine,risk51,channel190,short195
from short125 import NAMES,STEP as Q,DAY,DIGEST

MODELS=['base','win48','win72','dynamic','weak','combined']


def exits(net,p,v):
    if not len(net)==len(p)==len(v)==289:
        raise ValueError('window')
    dynamic=288
    for i in range(96,288,16):
        if net[i]<=0 or p[i]<=p[i-16] or fsum(v[i-16:i])<fsum(v[i-32:i-16]):
            dynamic=i+1
            break
    return dict(base=96,win48=192 if net[96]>0 else 97,win72=288 if net[96]>0 else 97,
                dynamic=dynamic,weak=17 if net[16]<=0 else 96,combined=17 if net[16]<=0 else dynamic)


def marks(bars,rates,t,bp):
    times=range(t,t+3*DAY+Q,Q)
    if times[-1]>=risk51.WINDOWS['OKX'][1] or bp not in (7,14):
        raise ValueError('locked')
    p=np.array([bars[u][0] for u in times])
    v=np.array([bars[u][4] for u in times])
    if not np.isfinite([p,v]).all() or min(p)<=0 or min(v)<0:
        raise ValueError('invalid market')
    funding=np.cumsum([0.]+[bars[u][0]*rates.get(u,0.) for u in times[1:]])
    pnl=100/p[0]*(p-p[0]-funding-(p+p[0])*bp/10000)
    return pnl,p,v


def run(root,source,out):
    base={era:rows for era,bp,_,rows,_ in engine.inputs(source) if bp==7}
    rows,edges,tracks=[],[],[]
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
            for t,end,r7,r14,s in sorted(events):
                if not a<=t<end<z or end-t!=DAY:
                    raise ValueError('calendar')
                bars,rates=panel[s]
                for bp,r in [(7,r7),(14,r14)]:
                    k=dict(market=name,bp=bp,entry=t,symbol=s)
                    if t+3*DAY>=z:
                        edges.append(dict(**k,reason='cutoff'))
                        continue
                    net,p,v=marks(bars,rates,t,bp)
                    if name!='reprice' and abs(net[96]-100*r)>1e-6:
                        raise ValueError('M23 baseline')
                    steps=exits(net,p,v)
                    if any(v[i]<=0 for i in [0,16,96,192,288,*steps.values()]):
                        raise ValueError('no execution price')
                    if min(v)<=0:
                        edges.append(dict(**k,reason='kept_no_exit_affected',missing=int((v==0).sum())))
                    prev=fsum(bars[u][4] for u in range(t-16*Q,t,Q))
                    rows.append(dict(**k,net4=net[16],ret4=100*(p[16]/p[0]-1),
                        vol4=fsum(v[:16])/prev if prev else None,fix48=net[192],fix72=net[288],
                        **{m:net[i] for m,i in steps.items()},**{m+'_step':i for m,i in steps.items()}))
                    tracks.append([net,p,v])
    if len(rows)!=1342:
        raise ValueError('population')
    pd.DataFrame(rows).to_csv(out/'events.csv',index=False)
    pd.DataFrame(edges,columns=['market','bp','entry','symbol','reason','missing']).to_csv(out/'edges.csv',index=False)
    np.save(out/'tracks.npy',np.asarray(tracks))
    print(len(rows),'complete paths,',len(edges),'flagged')


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
