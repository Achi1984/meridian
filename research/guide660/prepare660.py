"""Generate transfer ledgers with the fixed Guide610 engine and archived inputs."""
import sys,json,statistics
from pathlib import Path
from math import isclose
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'guide610'))
from prepare610 import prices,stamp,STEP,save,state,read,fill,run
from fetch660 import COINS


def tape(start,end,bars,minutes,btc,issues):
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
        if not s:
            continue
        closes=[a[4] for a in hist]+[c]
        ret=[b/a-1 for a,b in zip(closes,closes[1:])]
        sigma=statistics.pstdev(ret)
        size=min(100.,.5/sigma) if sigma else 100.
        rising=statistics.pstdev(ret[24:])>statistics.pstdev(ret[:24])
        o,hi,lo,v=minutes[t]
        _,base,high,low,_=bars[t]
        if o!=base or not high>=hi>=lo>=low or v<=0:
            issues.append((t,"noquote"))
            v=0
        limit=fill(s,c,o,hi,lo) if v>0 else None
        ambiguous=limit is not None and (hi>=o*1.06 if s==1 else lo<=o*.94)
        if ambiguous:
            issues.append((t,"sequence"))
        signals[t]=(s,neutral,size,rising,limit,ambiguous)
    return signals


def collect(check=None):
    btc=prices()
    pinned=json.loads((ROOT/'guide360/pins.json').read_text())
    hashes={}
    issues=[]
    files={}
    for i,coin in enumerate(COINS):
        with open(f'part{i}') as f:
            for y,h,minutes in map(json.loads,f):
                assert all('/'+coin+'USDT/' in k for k in h)
                hashes.update(h)
                files[coin,y]={int(t):v for t,v in minutes.items()}
    assert len(files)==30 and len(hashes)==330
    for i in range(10):
        bycoin=defaultdict(list)
        with open(ROOT/f'guide360/part{i}') as f:
            for k,coin,y,*values in map(json.loads,f):
                if k!='lf':
                    continue
                h,source,fees=values
                assert coin==COINS[i]
                assert h==pinned[coin+str(y)]
                rates={int(t):v for t,v in fees.items()}
                bars={a[0]:a[:5] for a in source}
                start,end=stamp(y),stamp(y,12)
                q=files.pop((coin,y))
                audit=[]
                sig=tape(start,end,bars,q,btc,audit)
                issues.extend((coin,t,k,int(sig[t][1])) for t,k in audit)
                ambiguous={t for t,k in audit if k=='sequence'}
                # The exit horizon on the reference path is unchanged. Cap any
                # positive price contribution below for ambiguous passive fills.
                signals={t:(*s[:-1],False) for t,s in sig.items()}
                ref={int(r['start']):r for r in read(ROOT/f'guide360/{coin}.csv') if int(r['year'])==y}
                for mode in ('all','neutral','maker','mix'):
                    rows=list(run(start,end,bars,rates,signals,mode))
                    if mode=='neutral' and check:
                        check(bars,signals,[r[0] for r in rows],end)
                    for t,u,s,e,x,fund,size,neutral,rising,kind in rows:
                        if mode=='all':
                            r=ref.pop(t)
                            assert all(isclose(float(r[k]),v,abs_tol=1e-10) for k,v in zip(
                                'end side entry exit funding size'.split(),(u,s,e,x,fund,size)))
                            continue
                        if kind=='maker' and t in ambiguous and s*(x-e)>0:
                            x=e
                        bycoin[(y,t,u,s,e,x,fund,size,rising,kind)].append(mode)
                assert not ref
        if not check:
            save(COINS[i],'year start end side entry exit funding size rising kind modes',
                 [[*row,'+'.join(m)] for row,m in sorted(bycoin.items())])
    assert not files
    if not check:
        Path('pins.json').write_text(json.dumps(hashes,sort_keys=True,indent=1)+'\n')
        save('issues','coin start reason neutral',sorted(issues))


if __name__=='__main__':
    collect()
