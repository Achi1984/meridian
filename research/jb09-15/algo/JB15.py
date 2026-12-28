"""JB15 isolated transfer test. python JB15.py path/to/ALGO.json"""
from pathlib import Path
import sys, json, csv, hashlib, math
from datetime import datetime, timezone
from collections import defaultdict

def stamp(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).isoformat()
q=900000
data=Path(sys.argv[1] if len(sys.argv)>1 else 'ALGO.json').read_bytes()
assert hashlib.sha256(data).hexdigest()=='a648f499213ebbd04c4f87e015c5ddce76c16f6a2d69a97fb43c5bcc7b1f7794'
raw=json.loads(data)
bars=raw['bars']
rates={int(k):v for k,v in raw['rates'].items()}
assert [r['time'] for r in bars]==list(range(1780099200000,1796083200000,q))
assert sorted(rates)==list(range(1780099200000,1796083200000,q*32))
assert stamp(bars[-1]['time'])[:4]=='2026'
a=b=bars[0]['close']
days=defaultdict(list)
tick=.0001
for row in bars:
    t,o,h,l,c=(row[f] for f in ('time','open','high','low','close'))
    assert 0<l<=min(o,c)<=max(o,c)<=h and row['volume']>=0
    if any(abs(v*10000-round(v*10000))>1e-6 for v in [o,h,l,c]):tick=.00001
    a+=2*(c-a)/9
    b+=(c-b)/11
    days[t//86400000].append((t,o,h,l,c,(a>b)-(a<b),tick))
assert len(days)==185 and all(len(g)==96 for g in days.values())
def run(cap):
    history=[]
    for g in days.values():
        levels=sorted({x for pair in history[-5:] for x in pair})
        history.append((max(b[2] for b in g),min(b[3] for b in g)))
        if len(history)<=5:continue
        pending={}
        busy=-1
        for i,(t,o,h,l,c,trend,step) in enumerate(g[:-1]):
            if i<=busy:continue
            prev=g[i-1][4] if i else o
            signals=[]
            for x,(d,j) in list(pending.items()):
                if i-j>2:del pending[x]
                elif (c-x)*d<0:
                    del pending[x]
                    if (c-o)*d<0:signals.append((x,j))
            for x in levels:
                if (prev-x)*trend<=0<(c-x)*trend:pending[x]=(trend,i)
            if not signals:continue
            s=1 if c>o else -1
            x,j=min(signals,key=lambda z:abs(c-z[0]))
            targets=[v for v in levels if (v-c)*s>0]
            if not targets:continue
            target=min(targets,key=lambda v:abs(c-v))
            stop=round(l-step if s==1 else h+step,5)
            entry=g[i+1][1]
            if min((entry-stop)*s,(entry-x)*s,(target-entry)*s)<=0:continue
            qty=math.floor(min(1000/entry,5/abs(entry-stop)))
            pending.clear()
            fund=0.
            last=min(i+cap//15,len(g)-1)
            for k in range(i+1,last+1):
                tt,op,hi,lo,cl,_,_=g[k]
                if k>i+1 and tt in rates:fund-=s*qty*op*rates[tt]
                price=cl
                why='day_end' if k==len(g)-1 else 'cap'
                if (op-stop)*s<=0:price,why=op,'stop_gap';break
                if (op-target)*s>=0:price,why=target,'target_gap';break
                if (lo<=stop if s==1 else hi>=stop):price,why=stop,'stop';break
                if (hi>=target if s==1 else lo<=target):price,why=target,'target';break
            busy=k
            gross=(price-entry)*s*qty
            cost=(entry+price)*qty*.0007
            assert g[i+1][0]>g[j][0] and 1<=i-j<=2 and (k-i)*15<=cap
            yield dict(cap=cap,side='long' if s==1 else 'short',breakbar=stamp(g[j][0]),level=x,entrytime=stamp(g[i+1][0]),entry=entry,qty=qty,step=step,stop=stop,target=target,exitbar=stamp(tt),exit=price,reason=why,gross=gross,funding=fund,cost=cost,net=gross+fund-cost,double=gross+fund-2*cost)
def stats(cap,side,group):
    peak=equity=1000.
    dd=0.
    for r in group:
        equity+=r['net']
        peak=max(peak,equity)
        dd=min(dd,equity/peak-1)
    n=[r['net'] for r in group]
    return dict(cap=cap,side=side,n=len(n),win_pct=100*sum(v>0 for v in n)/len(n),dd_pct=100*dd,ex5=sum(sorted(n)[:-5]),**{k:sum(r[k] for r in group) for k in ('gross','funding','cost','net','double')})
def write(name,items):
    with open(Path(__file__).with_name(name),'w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=items[0])
        writer.writeheader()
        writer.writerows(items)
trades=[]; results=[]
for cap in (120,240):
    rows=list(run(cap))
    assert all(r['exitbar']<s['entrytime'] for r,s in zip(rows,rows[1:]))
    trades.extend(rows)
    for side in ('all','long','short'):
        results.append(stats(cap,side,[r for r in rows if side=='all' or r['side']==side]))
write('JB15_trades.csv',trades)
write('JB15_results.csv',results)
