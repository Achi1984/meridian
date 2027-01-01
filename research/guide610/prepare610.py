"""Rebuild independent event sequences using pinned inputs, no live connections."""
from pathlib import Path
import sys,json,statistics
from collections import defaultdict
from math import isclose
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'guide560'))
from prepare560 import prices,stamp,STEP,save,state,read
from study410 import fill

WINDOWS=[('23',stamp(2023,8)+2*86400,stamp(2024)),('D24',stamp(2024,12),stamp(2025)),
         ('D25',stamp(2025,12),stamp(2026))]+[(str(y),stamp(y),stamp(y,12)) for y in range(2024,2027)]


def archive():
    bars={}
    minutes={}
    rates={}
    pins={}
    old=json.loads((ROOT/'guide260/pins.json').read_text())
    for y in range(2023,2027):
        months,h=json.loads(Path(f'part{y}').read_text())
        assert all(old[k]==v for k,v in h.items() if k in old)
        pins.update(h)
        for b,q,f in months:
            bars.update((a[0],a) for a in b)
            minutes.update((int(k),v) for k,v in q.items())
            rates.update((int(k),v) for k,v in f.items())
    assert len(pins)==120
    return bars,minutes,rates,pins


def tape(start,end,bars,minutes,btc,check=None):
    signals={}
    for t in range(start+1800,end,1800):
        hist=[bars[t-j*1800] for j in range(49,1,-1)]
        h=[a[2] for a in hist]
        l=[a[3] for a in hist]
        c=bars[t-1800][4]
        s=int(c>max(h))-int(c<min(l))
        j=t//STEP*STEP-STEP
        a,b=btc[j-42*STEP],btc[j]
        neutral=state(a,b)==0
        if check:
            check(h,l,c,a,b,s if neutral else 0)
        if not s:
            continue
        closes=[a[4] for a in hist]+[c]
        ret=[b/a-1 for a,b in zip(closes,closes[1:])]
        sigma=statistics.pstdev(ret)
        size=min(100.,.5/sigma) if sigma else 100.
        rising=statistics.pstdev(ret[24:])>statistics.pstdev(ret[:24])
        o,hi,lo,v=minutes[t]
        _,base,high,low,_=bars[t]
        assert o==base and high>=hi>=lo>=low, (t,"inconsistent signal")
        limit=fill(s,c,o,hi,lo) if v>0 else None
        ambiguous=limit is not None and (hi>=o*1.06 if s==1 else lo<=o*.94)
        signals[t]=(s,neutral,size,rising,limit,ambiguous)
    return signals


def run(start,end,bars,rates,signals,mode):
    side=0
    for t in range(start,end,1800):
        _,o,h,l,c=bars[t]
        sig=signals.get(t)
        direction=sig[0] if sig else 0
        same=side==direction
        if side:
            fund-=side*rates.get(t,0)*o
            x=None
            if side*(o-stop)<=0:
                x=o
            elif side*(o-target)>=0:
                x=target
            elif direction==-side or t-entered>=86400:
                x=o
            if x is not None:
                yield entered,t,side,e,x,fund,size,int(neutral),int(rising),kind
                side=0
        if direction and not same and (mode=='all' or sig[1]):
            assert not side
            s,neutral,size,rising,limit,ambiguous=sig
            passive=mode=='maker' or (mode=='mix' and not rising)
            if passive and limit is None:
                yield t,t,s,o,o,0.,size,int(neutral),int(rising),'miss'
                continue
            assert not passive or not ambiguous, 'minute sequencing uncertain'
            e=limit if passive else o
            kind='maker' if passive else 'active'
            side,entered,fund=s,t,0.
            stop,target=o*(1-.02*s),o*(1+.06*s)
        if side:
            adverse,fav=(l,h) if side==1 else (h,l)
            if side*(adverse-stop)<=0 or side*(fav-target)>=0 or t+1800==end:
                x=stop if side*(adverse-stop)<=0 else target if side*(fav-target)>=0 else c
                yield entered,t+1800,side,e,x,fund,size,int(neutral),int(rising),kind
                side=0


def rebuild(check=None):
    btc=prices()
    bars,minutes,rates,pins=archive()
    rows=defaultdict(list)
    ref={int(r['start']):r for r in read(ROOT/'guide560/wld.csv') if 'base' in r['modes'].split('+')}
    for tag,start,end in WINDOWS:
        s=tape(start,end,bars,minutes,btc,check)
        for mode in ('all','neutral','maker','mix'):
            for r in run(start,end,bars,rates,s,mode):
                if mode=='all':
                    if len(tag)==4:
                        b=ref.pop(r[0])
                        assert all(isclose(float(b[k]),v,abs_tol=1e-10) for k,v in zip('start end side entry exit funding size'.split(),r))
                        assert (int(b['regime'])==0)==bool(r[7])
                    if not r[7]:
                        continue
                rows[(tag,*r)].append(mode)
    assert not ref
    return [list(r)+['+'.join(m)] for r,m in sorted(rows.items())],pins


if __name__=='__main__':
    rows,pins=rebuild()
    save('trades','window start end side entry exit funding size neutral rising kind modes',rows)
    Path('pins.json').write_text(json.dumps(pins,indent=1,sort_keys=True)+'\n')
