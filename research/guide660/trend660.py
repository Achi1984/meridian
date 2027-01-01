"""Chronological variants of Guide560 with the same base-entry shadow."""
import json,sys
from pathlib import Path
from collections import defaultdict
from contextlib import chdir
from math import isclose
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'guide560'))
from prepare560 import prices,phase,distance,reject,save,replay
from study560 import panels


def accelerating(b,i):
    return b[i-4][4]-b[i-1][4] > b[i-7][4]-b[i-4][4]


def sequence(b,rates,btc,base):
    seen=None
    streams=[{} for _ in range(4)]
    ends=[-1]*4
    for i,(t,o,*_) in enumerate(b):
        last=seen
        seen=rates.get(t,seen)
        if i<56 or last is None or t<=min(ends):
            continue
        p=b[i-1][4]
        window=b[i-56:i-1]
        s=int(p>max(a[2] for a in window))-int(p<min(a[3] for a in window))
        if not s or s*last>.0005:
            continue
        d=distance(b,i)
        if .0016*o>=.1*d or reject(b,i,s,d):
            continue
        veto=False
        if s==-1 and t not in base and phase(btc,t)==-1:
            veto=b[i-7][4]-p>=d
        fast=accelerating(b,i) if veto else None
        available=[k for k in range(4) if t>ends[k] and not (veto and k in (1,2 if fast else 3))]
        if not available:
            continue
        stop=o-s*d
        funding=0.
        for j in range(i,len(b)):
            u,a,h,l,close=b[j]
            if j>i:
                funding-=s*rates.get(u,0)*b[j-1][4]
            hit=l<=stop if s==1 else h>=stop
            if hit or j==len(b)-1:
                x=(min(a,stop) if s==1 else max(a,stop)) if hit else close
                gross=s*(x-o)+funding
                cost=.0008*(o+x)
                risk=d+.0016*o
                for k in available:
                    ends[k]=u
                    streams[k][t]=(u,s,int(hit and j-i<6),(gross-cost)/risk,(gross-2*cost)/risk)
                break
            trail=b[j-19:j+1]
            stop=max(stop,min(r[3] for r in trail)) if s==1 else min(stop,max(r[2] for r in trail))
    return streams


def build():
    btc=prices()
    expected=[defaultdict(dict),defaultdict(dict)]
    with chdir(ROOT/'guide560'):
        for p,a,_,b in panels():
            for j,g in enumerate([a,b]):
                for (c,t),r in g.items():
                    expected[j][c,int(r['year'])][t]=r
    out=[]
    for n in range(10):
        with open(ROOT/f'guide410/part{n}') as f:
            for k,c,y,*values in map(json.loads,f):
                if k!='gt':
                    continue
                bars,rates=values
                rates={int(t):v for t,v in rates.items()}
                base={r['start'] for r in replay(bars,rates)}
                streams=sequence(bars,rates,btc,base)
                for j in (0,1):
                    ref=expected[j].pop((c,y))
                    assert streams[j].keys()==ref.keys()
                    for t,(end,s,fast,v,w) in streams[j].items():
                        r=ref[t]
                        assert (end,s,fast)==tuple(int(r[key]) for key in ('end','side','fast'))
                        assert isclose(v,float(r['net']),abs_tol=1e-10) and isclose(w,float(r['stress']),abs_tol=1e-10)
                for t in set().union(*streams):
                    present=[i for i in range(4) if t in streams[i]]
                    row=streams[present[0]][t]
                    assert all(streams[i][t]==row for i in present)
                    out.append([r['panel'],c,y,t,*row,sum(1<<i for i in present)])
    assert not any(expected)
    save('trend','panel coin year start end side fast net double mask',sorted(out))


if __name__=='__main__':
    build()
