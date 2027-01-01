"""Rebuild compact features and alternate exits from predecessor archives."""
import csv,json,sys
from pathlib import Path
from statistics import mean
from math import fsum,isclose
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'guide460'),str(ROOT/'guide-3586')]
from replay import replay
from study460 import read,state,inputs as original
from contextlib import chdir

def inputs():
    with chdir(ROOT/"guide460"):
        return original()


def stamp(y,m=1):
    return int(datetime(y,m,1,tzinfo=timezone.utc).timestamp())


def save(name,header,rows):
    with open(name+'.csv','w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)


def rsi(closes):
    assert len(closes)==15
    d=[b-a for a,b in zip(closes,closes[1:])]
    total=fsum(map(abs,d))
    return 100*fsum(max(0,x) for x in d)/total if total else 50.


def stop(side,entry,level,o,h,l):
    price=entry*(1+side*level)
    if side*(o-price)<=0:
        return o
    if l<=price<=h:
        return price
    return None


def trend():
    phases={int(r['start']):state(r['prior'],r['current']) for r in read(ROOT/'guide460/btc.csv')}
    wanted={(r['coin'],int(r['start'])):r for r in read(ROOT/'guide410/trend.csv')
            if r['replay']=='1' and r['base']=='0' and r['side']=='-1' and phases[int(r['start'])]==-1}
    flags={}
    months=set()
    for k,d,_,_,events in json.loads((ROOT/'guide310/archives.json').read_text()):
        if k=='BTC':
            months.add(d)
        if k=='proxy':
            flags.update(events)
    evidence=[]
    btc=[]
    for n in range(10):
        with open(ROOT/f'guide410/part{n}') as f:
            for k,c,y,*values in map(json.loads,f):
                if k!='gt':
                    continue
                bars,rates=values
                if c=='BTC':
                    tape=[b for b in bars if b[0]<stamp(y,12)]
                    assert tape[-1][0]+14400==stamp(y,12)
                    for x in replay(tape,{int(t):r for t,r in rates.items()}):
                        btc.append([y,x['start'],x['end']+14400,x['side'],x['entry'],x['exit'],x['funding']])
                for i,(t,*_) in enumerate(bars):
                    if (c,t) not in wanted:
                        continue
                    a=wanted.pop((c,t))
                    closes=[b[4] for b in bars[i-15:i]]
                    atr=mean(max(bars[j][2],bars[j-1][4])-min(bars[j][3],bars[j-1][4]) for j in range(i-20,i))
                    hours=range(t-23*3600,t+1,3600)
                    known=all(datetime.fromtimestamp(h-3600,timezone.utc).strftime('%Y-%m') in months
                              and flags.get(h)!=0 for h in hours)
                    pressure=int(any(flags.get(h)==-1 for h in hours)) if known else -1
                    evidence.append([a['panel'],c,t,a['fast'],a['net'],a['stress'],rsi(closes),
                                     (closes[-7]-closes[-1])/atr,pressure,*closes])
    assert not wanted and len(evidence)==183
    save('shorts','panel coin start fast net stress rsi drop pressure '+' '.join('c'+str(i) for i in range(15)),sorted(evidence))
    save('btc','year start end side entry exit funding',sorted(btc))


def paths(r,bars,rates,i,checks=None):
    e,s=r['entry'],r['side']
    end=r['end']
    assert bars[i][1]==e
    armed=False
    out={}
    funding=0.
    target=e*(1+.06*s)
    for t,o,h,l,c,*_ in bars[i:i+49]:
        if t> end:
            break
        if t>r['start']:
            funding-=s*o*rates.get(str(t),0.)
        if t==end:
            assert isclose(funding,r['funding'],abs_tol=1e-10)
            break
        if armed:
            if 'next' not in out:
                out['next']=(o,funding)
            for name,level in [('flat',0.),('lock',.01)]:
                if name in out:
                    continue
                px=stop(s,e,level,o,h,l)
                if checks is not None:
                    checks(s,e,level,o,h,l,px)
                if px is not None:
                    out[name]=(px,funding)
        if s*(l if s==1 else h)<=s*(e*(1-.02*s)) or s*(h if s==1 else l)>=s*target or t==bars[-1][0]:
            assert t+1800==end and isclose(funding,r['funding'],abs_tol=1e-10)
            break
        if s*(c-e)>=.02*e:
            armed=True
    return [v for k in ('flat','lock','next') for v in out.get(k,(r['exit'],r['funding']))]


def exits(checks=None):
    base=[r for r in inputs() if r['name']=='WLD']
    pins=json.loads((ROOT/'guide260/pins.json').read_text())
    for y in range(2024,2027):
        bars,rates,h=json.loads((ROOT/f'guide260/part{y}').read_text())['WLD']
        assert all(pins[k]==v for k,v in h.items())
        index={b[0]:i for i,b in enumerate(bars)}
        for r in base:
            if r['year']==y:
                yield [r['start'],*paths(r,bars,rates,index[r['start']],checks)]


if __name__=='__main__':
    trend()
    save('exits','start flat fflat lock flock next fnext',exits())
