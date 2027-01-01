"""Rebuild 7-day features and venue-specific neutral ledgers."""
import json,sys,hashlib
from pathlib import Path
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'guide660'))
from prepare660 import run,tape,prices,stamp,STEP,save,read
from prepare610 import WINDOWS


def breadth():
    markets={r['coin'] for r in read(ROOT/'guide410/trend.csv') if r['panel']=='Alt'}-{'BTC'}
    data={}
    for i in range(10):
        with open(ROOT/f'guide410/part{i}') as f:
            for k,c,y,*a in map(json.loads,f):
                if k=='gt' and y>=2024:
                    data[c,y]={r[0]:r[4] for r in a[0]}
    out=[]
    for r in read(ROOT/'guide510/shorts.csv'):
        c,t=r['coin'],int(r['start'])
        if t<stamp(2024) or float(r['drop'])<2:
            continue
        y=next(y for y in (2026,2025,2024) if stamp(y)<=t)
        def change(coin):
            a=data[coin,y]
            return a[t-STEP]/a[t-43*STEP]-1
        peers=[change(k) for k in sorted(markets-{c})]
        assert len(markets)==19 and change('BTC')<-.02
        out.append([r['panel'],c,t,y,r['net'],r['stress'],change(c),change('BTC'),json.dumps(peers,separators=(',',':'))])
    assert len(out)==107
    save('breadth','panel coin start year net double asset btc peers',out)


def keyint(d):
    return {int(t):v for t,v in d.items()}


def unpack(src,pins):
    months,digests=json.loads(src.read_text())
    pins.update(digests)
    bars,q,rates={},{},{}
    for b,m,f in months:
        bars.update((a[0],a) for a in b)
        q.update(keyint(m))
        rates.update(keyint(f))
    return bars,q,rates


def ledger():
    groups=defaultdict(list)
    pins={}
    btc=prices()
    issues=[]
    def record(c,label,a,b,bars,q,rates,ref):
        sig=tape(a,b,bars,q,ref,issues)
        assert {k:v[:4] for k,v in sig.items()}=={k:v[:4] for k,v in active_signals(a,b,bars,ref).items()}
        for mode in (('neutral','maker','mix') if label in ('23','D24','D25') else ('neutral',)):
            for row in run(a,b,bars,rates,sig,mode):
                groups[c,label,*row].append(mode)
    for i,(tag,a,b) in enumerate(WINDOWS[:3]):
        record('SOL',tag,a,b,*unpack(Path('part'+str(i)),pins),btc)
    start=stamp(2026,10)+14*86400
    end=stamp(2026,12)
    w=ROOT/'guide610/part2026'
    assert all(json.loads((ROOT/'guide610/pins.json').read_text())[k]==v for k,v in json.loads(w.read_text())[1].items())
    record('WLD','BN',start,end,*unpack(w,pins),btc)
    with open(ROOT/'guide360/part1') as f:
        h,source,fees=next(row[3:] for row in map(json.loads,f) if row[:3]==['lf','SOL',2026])
    assert h==json.loads((ROOT/'guide360/pins.json').read_text())['SOL2026']
    with open(ROOT/'guide660/part1') as f:
        h,q=next(row[1:] for row in map(json.loads,f) if row[0]==2026)
    assert all(json.loads((ROOT/'guide660/pins.json').read_text())[k]==v for k,v in h.items())
    record('SOL','BN',start,end,{r[0]:r[:5] for r in source},keyint(q),keyint(fees),btc)
    for c in ('WLD','SOL'):
        src=Path(c+'.json')
        pins[src.name]=hashlib.sha256(src.read_bytes()).hexdigest()
        bars,rates,local=map(keyint,json.loads(src.read_text()))
        local={t:v[4] for t,v in local.items()}
        for label,a,b,ref in [('OKX',start,end,btc),('Dec',end,end+30*86400,local)]:
            sig=active_signals(a,b,bars,ref)
            for row in run(a,b,bars,rates,sig,'neutral'):
                groups[c,label,*row].append('neutral')
    print('minute audit',issues)
    save('trades','coin window start end side entry exit funding size neutral rising kind modes',
         [[*k,'+'.join(v)] for k,v in sorted(groups.items())])
    Path('pins.json').write_text(json.dumps(pins,indent=1,sort_keys=True)+'\n')


import statistics
from prepare610 import state
def active_signals(start,end,bars,btc):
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
        signals[t]=(s,neutral,size,rising,None,False)
    return signals


if __name__=='__main__':
    breadth()
    ledger()
