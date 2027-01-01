"""Rebuild compact research inputs from part0..5 and Guide50 unit0..7."""
import csv,json,math,sys
from pathlib import Path
from decimal import Decimal
from statistics import correlation, mean
from datetime import datetime, timezone
from collect import COINS, MARKETS, ROOT
from replay import stamp

STEP=14400


def rho(a,b,sa,sb):
    if len(a)!=len(b) or len(a)<180 or min(a)==max(a) or min(b)==max(b):
        return None
    return sa*sb*correlation(a,b)


def write(name,items):
    with open(name,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=items[0],lineterminator='\n')
        w.writeheader()
        w.writerows(items)


def records(stem,n):
    for i in range(n):
        with open(stem+str(i)) as f:
            yield from map(json.loads,f)


def trend():
    inputs=list(records('part',5))
    assert len(inputs)==len(set((x[0],x[1]) for x in inputs))==55
    btc={}
    evidence={}
    for c,y,raw,*rest in inputs:
        if c=='BTC':
            assert raw!='ERROR'
            evidence[str(y)]=[h for h,r in raw]
            for h,rows in raw:
                for t,p in rows:
                    assert t not in btc and Decimal(p)>0
                    btc[t]=Decimal(p)
    returns={}
    trades=[]
    for c,y,h,*rest in sorted(inputs):
        if c=='BTC':
            continue
        evidence[c+str(y)]=h if h!='ERROR' else rest[0]
        if h=='ERROR':
            continue
        closes,rows=rest
        returns[c,y]=[b/a-1 for a,b in zip(closes,closes[1:])]
        for t in rows:
            start=t['start']
            a,b=btc[start-43*STEP],btc[start-STEP]
            assert t['distance']>0 and t['atr']>0
            trades.append(dict(coin=c,year=y,start=start,end=t['end']+STEP,
                side=t['side'],prior=a,now=b,distance=t['distance'],atr=t['atr'],
                base=t['net'],stress=t['stress']))
    Path('coverage.json').write_text(json.dumps(evidence,indent=1,sort_keys=True)+'\n')
    trades.sort(key=lambda t:(t['start'],t['coin']))
    pairs=[]
    for j,t in enumerate(trades):
        y=t['year']
        i=(t['start']-stamp(y,1))//STEP
        def hist(c):
            return returns[c,y][max(0,i-181):i-1]
        for k in range(j-1,-1,-1):
            u=trades[k]
            if u['year']!=y:
                break
            if u['end']<=t['start']:
                continue
            assert u['coin']!=t['coin']
            z=rho(hist(t['coin']),hist(u['coin']),t['side'],u['side'])
            pairs.append(dict(new=j,old=k,rho=z))
    write('trend.csv',trades)
    write('pairs.csv',pairs)


def liquid():
    hashes=json.loads((ROOT/'guide50/hashes.json').read_text())
    extra={}
    for d,s,h,values in map(json.loads,open('part5')):
        assert h==hashes[d][1+MARKETS.index(s)]
        extra[d,s]=dict(values)
    windows={int(r['ts']):r for r in csv.DictReader(open(ROOT/'guide50/windows.csv'))}
    events=[]
    for day,h,rows in records('unit',8):
        if len(day)!=10:
            continue
        assert hashes[day]==h
        for i in range(0,24,2):
            ts,liq,oi0,oi1,*prices=rows[i]
            w=windows.get(ts)
            if not w or not (int(w['cluster']) and int(w['fall']) and int(w['n'])):
                continue
            assert ts%7200==0 and oi1<oi0 and rows[i+1][0]==ts+3600
            side=int(w['side'])
            usd=liq[0 if side==1 else 1][2]
            b,*alts=prices[0]
            vals=[]
            for j,(p,q,e,x) in enumerate(alts,1):
                if 0<=side*(q/p-1)<side*(b[1]/b[0]-1):
                    y=rows[i+1][4][j][3] if len(rows[i+1])==5 else extra[day,MARKETS[j]][ts+6900]
                    vals.append((x/e,y/e))
            short,long=map(mean,zip(*vals))
            assert len(vals)==int(w['n']) and abs(side*(short-1)*10000-11*(1+short)-float(w['lag11']))<1e-7
            events.append(dict(ts=ts,side=side,usd=usd,n=len(vals),short=short,long=long))
    assert len(events)==sum(int(w['cluster']) and int(w['fall']) and int(w['n'])>0
                            for t,w in windows.items() if not t%7200)
    write('events.csv',sorted(events,key=lambda r:r['ts']))


if __name__=='__main__':
    trend()
    liquid()
