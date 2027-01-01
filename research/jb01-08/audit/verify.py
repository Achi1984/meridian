"""Independent JB02 audit using only Python's standard library.
Run python audit/verify.py from the directory containing SPY1.csv, QQQ1.csv.
Minute open/close only. A 5-minute bar is a block of 10 observed prices.
For each candidate reversal bar we look BACK for a qualifying breakout.
"""
import csv
from collections import defaultdict,deque
from pathlib import Path
import math
import sys
half=set('2024-07-03 2024-11-29 2024-12-24 2025-07-03 2025-11-28 2025-12-24'.split())
def bars_for(symbol):
    days=defaultdict(list)
    with open(symbol+'1.csv') as f:
        for record in csv.DictReader(f):
            d,t=record['datetime'].split()
            if d>='2027-01-01': raise ValueError('reserved')
            if d in half and t>='13:00:00': continue
            assert 60*int(t[:2])+int(t[3:5])==570+len(days[d])//2
            days[d].extend([float(record['open']),float(record['close'])])
    assert list(days)==sorted(days)
    print(symbol,'sessions',len(days),'minutes',sum(len(p)//2 for p in days.values()),'open==close',sum(a==b for p in days.values() for a,b in zip(p[::2],p[1::2])))
    for d,p in days.items():
        assert len(p)==(420 if d in half else 780)
        yield d,p
def stamp(day,k):
    minute=570+k//2
    return f'{day} {minute//60:02}:{minute%60:02}:00'
def audit(symbol):
    f=s=None
    recently=deque(maxlen=5)
    for d,prices in bars_for(symbol):
        op=prices[::10]
        cl=prices[9::10]
        bias=[]
        for c in cl:
            if f is None:f=s=c
            f+=(c-f)*2/9
            s+=(c-s)/11
            bias.append((f>s)-(f<s))
        levels=sorted(set(x for pair in recently for x in pair))
        ready=len(recently)==5
        recently.append((min(prices),max(prices)))
        if not ready: continue
        first=0
        for i in range(1,len(cl)-1):
            if i<=first or op[i]==cl[i]: continue
            sign=1 if cl[i]>op[i] else -1
            crossed=None
            for x in sorted(levels,key=lambda x: abs(x-cl[i])):
                if sign*(cl[i]-x)<=0: continue
                for j in range(i-1,max(first,i-6)-1,-1):
                    if sign*(cl[j]-x)>0: break
                    prev=cl[j-1] if j else op[0]
                    if bias[j]==-sign and cl[j]!=x and sign*(prev-x)>=0:
                        crossed=x,j
                        break
                if crossed is not None:break
            if crossed is None:continue
            x,j=crossed
            better=[y for y in levels if sign*(y-cl[i])>0]
            if not better:continue
            target=min(better) if sign>0 else max(better)
            candle=prices[i*10:(i+1)*10]
            stop=min(candle)-0.01 if sign>0 else max(candle)+0.01
            a=(i+1)*10
            entry=prices[a]
            if min(sign*(entry-x),sign*(target-entry),sign*(entry-stop))<=0:continue
            qty=min(1000/entry,5/abs(entry-stop))
            for k in range(a,len(prices)):
                px=prices[k]
                if sign*(px-stop)<=0:
                    if k%2:px=stop
                    break
                if sign*(px-target)>=0:
                    px=target
                    break
            first=k//10+1
            pnl=sign*(px-entry)*qty
            cost=(px+entry)*qty/10000
            yield [symbol,stamp(d,10*j),x,stamp(d,a),entry,sign,stop,target,stamp(d,k),px,pnl,cost,pnl-cost]
if __name__=='__main__':
    dest=Path(__file__).with_name('audit.csv')
    with dest.open('w') as f:
        write=csv.writer(f)
        write.writerow('symbol breakout level entrytime entry sign stop target exitminute exit gross cost net'.split())
        for sym in ['SPY','QQQ']:
            rows=list(audit(sym))
            write.writerows(rows)
            print(sym,len(rows),[sum(r[j] for r in rows) for j in (-3,-2,-1)])
