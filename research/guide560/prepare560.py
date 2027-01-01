"""Reconstruct signals chronologically, isolated from trading code."""
import sys,json,statistics
from pathlib import Path
from math import isclose
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/k) for k in ('guide510','guide410','guide460')]
from prepare510 import inputs,stamp,read,save
from study460 import state
from prepare410 import reject
from replay import replay

STEP=14400


def prices():
    btc={}
    pins=json.loads((ROOT/'guide210/coverage.json').read_text())
    for i in range(5):
        with open(ROOT/f'guide210/part{i}') as f:
            for c,y,data,*_ in map(json.loads,f):
                if c=='BTC':
                    assert [h for h,_ in data]==pins[str(y)]
                    for _,bars in data:
                        btc.update(bars)
    return btc


def phase(btc,t):
    j=t//STEP*STEP-STEP
    return state(btc[j-42*STEP],btc[j])


def distance(b,i):
    return 2*statistics.mean(max(b[j][2],b[j-1][4])-min(b[j][3],b[j-1][4]) for j in range(i-20,i))


def sequence(c,y,b,rates,btc,base,check=None):
    seen=None
    vetoes=[]
    streams=[{},{}]
    ends=[-1,-1]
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
            if check:
                check(b[i-21:i],veto)
            if veto:
                vetoes.append((t,t>ends[0],t>ends[1]))
        available=[k for k in (0,1) if t>ends[k] and not (k and veto)]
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
    return streams[0],streams[1],vetoes


def trend(btc,check=None):
    refs=defaultdict(dict)
    for r in read(ROOT/'guide410/trend.csv'):
        if r['replay']=='1':
            refs[r['coin'],int(r['year'])][int(r['start'])]=r
    expected={(r['coin'],int(r['start'])) for r in read(ROOT/'guide510/shorts.csv') if float(r['drop'])>=2}
    changes=[]
    for n in range(10):
        with open(ROOT/f'guide410/part{n}') as f:
            for k,c,y,*values in map(json.loads,f):
                if k!='gt':
                    continue
                bars,rates=values
                rates={int(t):v for t,v in rates.items()}
                base={r['start'] for r in replay(bars,rates)}
                old,new,veto=sequence(c,y,bars,rates,btc,base,check)
                ref=refs.pop((c,y))
                panel=next(iter(ref.values()))['panel']
                assert old.keys()==ref.keys()
                for t,(end,s,fast,v,w) in old.items():
                    r=ref[t]
                    assert (end,s,fast)==tuple(int(r[key]) for key in ('end','side','fast'))
                    assert isclose(v,float(r['net']),abs_tol=1e-10) and isclose(w,float(r['stress']),abs_tol=1e-10)
                    if t in new:
                        assert old[t]==new[t]
                for t,a,b in veto:
                    if a:
                        expected.remove((c,t))
                    changes.append([panel,c,y,t,'veto',int(a),int(b),'','',''])
                for t in old.keys()^new.keys():
                    changes.append([panel,c,y,t,'add' if t in new else 'remove',*(new.get(t) or old[t])])
    assert not refs and not expected
    return sorted(changes)


def wld(bars,rates,y,btc,mode):
    side=signal=0
    for i,(t,o,h,l,c,v) in enumerate(bars):
        if t<stamp(y):
            continue
        same=side==signal
        if side:
            fund-=side*rates.get(str(t),0)*o
            x=None
            if side*(o-stop)<=0:
                x=o
            elif side*(o-target)>=0:
                x=target
            elif signal==-side or t-start>=(48 if mode=='longer' else 24)*3600:
                x=o
            if x is not None:
                yield start,t,side,e,x,fund,size,regime
                side=0
        if signal and not same:
            assert not side
            e,start,side,fund=o,t,signal,0.
            regime=phase(btc,t)
            closes=[a[4] for a in bars[i-49:i]]
            sigma=statistics.pstdev(b/a-1 for a,b in zip(closes,closes[1:]))
            size=min(100.,.5/sigma) if sigma else 100.
            stop,target=e*(1-.02*side),e*(1+.06*side)
        if side:
            adverse,fav=(l,h) if side==1 else (h,l)
            if side*(adverse-stop)<=0 or side*(fav-target)>=0 or i==len(bars)-1:
                x=stop if side*(adverse-stop)<=0 else target if side*(fav-target)>=0 else c
                yield start,t+1800,side,e,x,fund,size,regime
                side=0
            elif side*(c-e)>=.02*e and (mode in ('flat','lock') or (mode=='phase' and regime!=side)):
                stop=e if mode=='flat' else e*(1+.01*side)
        hist=bars[i-48:i]
        signal=int(c>max(b[2] for b in hist))-int(c<min(b[3] for b in hist))


def variants(btc):
    base={r['start']:r for r in inputs() if r['coin']=='WLD'}
    pins=json.loads((ROOT/'guide260/pins.json').read_text())
    groups=defaultdict(list)
    for y in range(2024,2027):
        bars,rates,h=json.loads((ROOT/f'guide260/part{y}').read_text())['WLD']
        assert all(pins[k]==v for k,v in h.items())
        for mode in ('base','flat','lock','phase','longer'):
            last=0
            for row in wld(bars,rates,y,btc,mode):
                assert last<=row[0]<row[1]
                last=row[1]
                if mode=='base':
                    r=base.pop(row[0])
                    assert all(isclose(r[k],v,abs_tol=1e-10) for k,v in zip('start end side entry exit funding size'.split(),row))
                groups[(y,*row)].append(mode)
    assert not base
    return [[*row,'+'.join(modes)] for row,modes in sorted(groups.items())]


if __name__=='__main__':
    btc=prices()
    save('changes','panel coin year start action end_or_old side_or_new fast net stress',trend(btc))
    save('wld','year start end side entry exit funding size regime modes',variants(btc))
