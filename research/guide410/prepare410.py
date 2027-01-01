"""Reconstruct complete post-veto entry sequences from the pinned 4h archives."""
import csv,json,statistics,sys
from pathlib import Path
from math import isclose
from fetch410 import ROOT
from replay import replay
import study410 as m


def reject(bars,i,side,distance):
    _,o,h,l,c=bars[i-1]
    prior=bars[i-56:i-1]
    level=(max if side==1 else min)(b[2 if side==1 else 3] for b in prior)
    return m.old.flags(side,o,h,l,c)[0] and side*(c-level)<.25*distance


def filtered(bars, rates):
    trades, side, last = [], 0, None
    for i, (t,o,h,l,c) in enumerate(bars):
        if side and t in rates:
            funding -= side * rates[t] * bars[i-1][4]
        if not side and i >= 56 and last is not None:
            prior = bars[i-56:i-1]
            price = bars[i-1][4]
            direction = int(price > max(b[2] for b in prior)) - int(price < min(b[3] for b in prior))
            distance = 2 * statistics.mean(max(bars[j][2],bars[j-1][4]) -
                                            min(bars[j][3],bars[j-1][4]) for j in range(i-20,i))
            if direction and direction*last <= .0005 and .0016*o < .1*distance and not reject(bars,i,direction,distance):
                entry, side, start, funding = o, direction, t, 0.
                stop = o - side*distance
                risk = distance + .0016*o
        if t in rates:
            last = rates[t]
        if not side:
            continue
        hit = l <= stop if side == 1 else h >= stop
        if hit or i == len(bars)-1:
            exit_px = (min(o,stop) if side == 1 else max(o,stop)) if hit else c
            gross = side*(exit_px-entry)
            cost = .0008*(entry+exit_px)
            trades.append(dict(start=start,end=t,side=side,entry=entry,exit=exit_px,
                               forced=not hit,funding=funding,risk=risk,
                               net=(gross+funding-cost)/risk,stress=(gross+funding-2*cost)/risk))
            side = 0
        else:
            window = bars[i-19:i+1]
            stop = (max(stop,min(b[3] for b in window)) if side == 1
                    else min(stop,max(b[2] for b in window)))
    return trades


def main():
    ref={}
    with m.chdir(ROOT/'guide360'):
        panels=m.old.panels()
    for tag,rows in zip(('Alt','Transfer'),panels):
        for t in rows:
            ref[t['coin'],t['start']]=(tag,t)
    out=[]
    minute={}
    pins={}
    for i in range(10):
        with open(f'part{i}') as f:
            for k,c,y,*values in map(json.loads,f):
                if k=='pf':
                    hashes,prices=values
                    pins[c+str(y)]=hashes
                    minute.update({(c,int(t)):a for t,a in prices.items()})
                    continue
                assert k=='gt'
                bars,rates=values
                rates={int(t):v for t,v in rates.items()}
                base={r['start']:r for r in replay(bars,rates)}
                new={r['start']:r for r in filtered(bars,rates)}
                tag=ref[c,min(base)][0]
                for t in sorted(base.keys()|new.keys()):
                    r=base.get(t) or new[t]
                    screen=False
                    if t in base:
                        p,x=ref.pop((c,t))
                        assert p==tag and isclose(r['net'],x['base'],abs_tol=1e-8)
                        screen=not x['reject'][8]
                        assert screen!=reject(bars,(t-bars[0][0])//14400,r['side'],(r['risk']-.0016*r['entry']))
                        if t in new:
                            assert new[t]==r and screen
                    fast=not r['forced'] and r['end']-t<86400
                    out.append([tag,c,y,t,r['end'],r['side'],int(t in base),int(screen),int(t in new),
                                int(fast),r['net'],r['stress']])
    assert not ref and len(pins)==9
    prior={}
    for y in range(2024,2027):
        bars,_,h=json.loads((ROOT/f'guide260/part{y}').read_text())['WLD']
        assert all(json.loads((ROOT/'guide260/pins.json').read_text())[k]==v for k,v in h.items())
        prior.update({('WLD',r[0]+1800):r[4] for r in bars})
    h=json.loads((ROOT/'guide360/pins.json').read_text())
    for i in range(10):
        with open(ROOT/f'guide360/part{i}') as f:
            for record in map(json.loads,f):
                k,c,y=record[:3]
                if k=='lf' and c in ('DOT','LINK'):
                    assert record[3]==h[c+str(y)]
                    prior.update({(c,r[0]+1800):r[4] for r in record[4]})
    for name,header,rows in [
        ('trend','panel coin year start end side base screen replay fast net stress',sorted(out)),
        ('quotes','coin start prior o h l v',[[c,t,prior[c,t],*p] for (c,t),p in sorted(minute.items())])]:
        with open(name+'.csv','w',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(header.split())
            w.writerows(rows)
    Path('pins.json').write_text(json.dumps(pins,sort_keys=True,indent=1)+'\n')


if __name__=='__main__':
    main()
