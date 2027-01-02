"""WT301–330. May 2026 UTC. Diagnostic cohorts are distinct from the portfolio."""
import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from fractions import Fraction
from math import fsum
from pathlib import Path
from statistics import correlation, mean

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'wt120'))
from study120 import flags, cascade
from execution import trade

COINS=('SOL','AVAX','LINK')
START=1777593600000  # May 1 2026 UTC
BAR=900000
DAYS=range(2,23)

def utc(k):
    return datetime.fromtimestamp((START+k*BAR)/1000,timezone.utc).isoformat()

def write(name,items):
    with open(name,'w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=items[0].keys(),lineterminator='\n')
        out.writeheader()
        out.writerows(items)

def pressure(d,v,b,w,c):
    v,b,w,c=(Fraction(str(x)) for x in (v,b,w,c))
    if d not in (-1,1) or min(v,w)<=0 or not (0<=b<=v and 0<=c<=w):
        raise ValueError('bad flow')
    return d*(2*b/v-1),d*(2*c/w-1)

def group(hour,records):
    grouped=defaultdict(list)
    for t,e,rx,d,size in records:
        if not (hour<=rx<hour+4*BAR and d in (-1,1) and 0<size<float('inf')):
            raise ValueError('bad liquidation')
        if t//BAR==rx//BAR:
            grouped[(t-START)//BAR].append((t//1000,d,size))
    return grouped

def direction(events):
    d=cascade([(t,s) for t,s,n in events])
    return d,fsum(n for t,s,n in events if s==d)

def build(s,raw,ctx):
    bars,btc=ctx['bars'],ctx['btc']
    oi,quote,rates=({int(k):v for k,v in ctx[key].items()} for key in ('oi','quote','rates'))
    assert len(bars)==len(btc)==len(quote)==2976 and len(raw)==504
    assert all(oi[k]>0 for k in range(96,22*96+1))
    assert all(b[4]>0 and btc[k]>0 and quote[k]>0 for k,b in enumerate(bars))
    counts=Counter()
    coverage=[]
    rows=[]
    for h in range(504):
        k0=96+h*4
        sha,values=raw[str(h)]
        if sha:
            assert len(sha)==64 and isinstance(values,list)
            groups=group(START+k0*BAR,values)
            counts['hours']+=1
            counts['messages']+=len(values)
            counts['usable']+=sum(map(len,groups.values()))
        else:
            counts['missing']+=1
        coverage.append(dict(market=s,utc=utc(k0),sha256=sha,events=len(values) if sha else None,
                             error='' if sha else values))
        for k in range(k0,k0+4):
            if sha:
                d,size=direction(groups.get(k,[]))
                if not d:continue
                counts['bursts']+=1
            if not (oi[k]>oi[k+1]>0 and btc[k+1]>btc[k-95]):continue
            flow=(*bars[k][4:6],*bars[k+1][4:6])
            if not sha:
                sides=[z for z in (-1,1) if all(flags(z,*flow,oi[k],oi[k+1]))]
                if not sides:continue
                d,=sides
            a,b=pressure(d,*flow)
            if a<=0:continue
            signal=all(flags(d,*flow,oi[k],oi[k+1]))
            assert signal==(b<a)
            if not sha:counts['optional']+=1
            elif signal:counts['known']+=1
            j=k+2
            last,status,r,z=trade(bars,rates,set(ctx['gaps']),j,len(bars),d)
            if status not in ('sl','tp','gap'):raise ValueError((s,j,status))
            rows.append(dict(market=s,k=k,utc=utc(k),d=d,optional=int(not sha),signal=int(signal),
                         exhausted=int(b<=0),initial=float(a),next_pressure=float(b),
                         volume=flow[0],buy=flow[1],next_volume=flow[2],next_buy=flow[3],
                         notional=size if sha else None,turnover=quote[k],strength=size/quote[k] if sha else None,
                         last=last,status=status,r=r,z=z,triple=2*z-r))
    return rows,coverage,dict(counts)

def ranks(xs):
    counts=Counter(xs)
    base=0
    rank={}
    for x,n in sorted(counts.items()):
        rank[x]=base+(n+1)/2
        base+=n
    return [rank[x] for x in xs]

def rho(xs,ys):
    if min(len(set(xs)),len(set(ys)))<2:return None
    return correlation(ranks(xs),ranks(ys))

def portfolio(rows):
    # For equal future occupancy, componentwise extrema suffice.
    init=(150.,150.,150.,0,0)
    state={-1:(init,init)}
    for row in rows:
        if not row['signal']:continue
        j=row['k']+2
        nxt={}
        def add(key,lo,hi):
            if key in nxt:
                a,b=nxt[key]
                lo=tuple(map(min,a,lo))
                hi=tuple(map(max,b,hi))
            nxt[key]=lo,hi
        def step(v):
            factors=[1+row[k] for k in ('r','z','triple')]
            assert min(factors)>0
            return tuple(x*y for x,y in zip(v,factors))+(v[3]+1,v[4]+int(row['r']>0))
        for busy,(lo,hi) in state.items():
            if busy>=j or row['optional']:add(max(busy,j-1),lo,hi)
            if busy<j:add(row['last'],step(lo),step(hi))
        state=nxt
    return {key:[min(lo[i] for lo,hi in state.values()),max(hi[i] for lo,hi in state.values())]
            for i,key in enumerate(('base','double','triple','trades','wins'))}

def split(rows):
    parts=[[10000*r['r'] for r in rows if r['exhausted']==x] for x in [0,1]]
    means=[mean(p) if p else None for p in parts]
    return dict(n=list(map(len,parts)),bp=means,delta=means[0]-means[1] if all(parts) else None)

def diagnostics(rows):
    observed=[r for r in rows if not r['optional']]
    base=[r for r in observed if r['signal']]
    return dict(n=len(base),rho=rho([r['strength'] for r in base],[r['r'] for r in base]),
                all_pressure=split(observed),base_pressure=split(base))

def mean_bounds(known,unknown):
    # For any fixed count, the lowest/highest possible subset is a sorted prefix.
    values=[]
    for reverse in [False,True]:
        total=fsum(known)
        n=len(known)
        if n:values.append(total/n)
        for x in sorted(unknown,reverse=reverse):
            total+=x
            n+=1
            values.append(total/n)
    return [min(values),max(values)] if values else None

def gap_pressure(rows):
    parts=[]
    for group in [0,1]:
        subset=[r for r in rows if r['signal'] and r['exhausted']==group]
        known=[10000*r['r'] for r in subset if not r['optional']]
        unknown=[10000*r['r'] for r in subset if r['optional']]
        if not known:return None
        parts.append(mean_bounds(known,unknown))
    return [parts[0][0]-parts[1][1],parts[0][1]-parts[1][0]]

def analyze(rows):
    result=diagnostics(rows)
    omitted={day:diagnostics([r for r in rows if r['k']//96+1!=day]) for day in DAYS}
    extremes={}
    for key in ['rho','all_pressure','base_pressure']:
        vals=[x[key] if key=='rho' else x[key]['delta'] for x in omitted.values()]
        ok=[v for v in vals if v is not None]
        extremes[key]=[min(ok),max(ok)] if len(ok)==21 else None
    result.update(portfolio=portfolio(rows),leave_day_out=extremes,base_gap_delta=gap_pressure(rows))
    return result,omitted

def main():
    report,omitted,sources={},{},{}
    ledger,coverage=[],[]
    for s in COINS:
        ctx=json.loads(Path(s+'context.json').read_text())
        raw=json.loads(Path(s+'archive.json').read_text())
        rows,hours,counts=build(s,raw,ctx)
        ledger.extend(rows)
        coverage.extend(hours)
        sources.update(ctx['files'])
        report[s],omitted[s]=analyze(rows)
        report[s]['counts']=counts
    write('ledger.csv',ledger)
    write('hours.csv',coverage)
    for name,obj in [('results',report),('omitted',omitted),('sources',sources)]:
        Path(name+'.json').write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n')
    print(report)

if __name__=='__main__':main()
