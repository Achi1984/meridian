"""Frozen offline test #2611. Inputs are aligned at UTC quarter hours."""
import sys, json, math, hashlib, csv
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from statistics import median
from bisect import bisect_left
from dataclasses import dataclass
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'m19'))
from ledger import guard, settle, save
from replay import STEP, END, START, signals
FIRST=END-365*96*STEP
SYMS=('ALGO','ETH','ENA')
FEATURES=('trend24','trend7d','highvol','funding_pos','volume3')
@dataclass
class Market:
    b:list
    r:dict
    v:list

def market(path):
    guard()
    d=json.loads(path.read_text())
    b=d['bars']
    r={int(k):float(x) for k,x in d['rates'].items()}
    times=[x['time'] for x in b]
    guard(*times,*r)
    if times!=list(range(FIRST,END,STEP)) or not r or not set(r)<=set(times): raise ValueError('calendar')
    gaps=[j-i for i,j in zip(sorted(r),sorted(r)[1:]+[END])]
    if min(r)!=FIRST or not all(g in (4*STEP,8*STEP,16*STEP,32*STEP) for g in gaps): raise ValueError('funding gap')
    if not all(math.isfinite(x) for x in r.values()): raise ValueError('rate')
    for x in b:
        if not (0<x['low']<=min(x['open'],x['close'])<=max(x['open'],x['close'])<=x['high']<math.inf and 0<=x['volume']<math.inf):
            raise ValueError('bar')
    return Market(b,r,[x['volume'] for x in b])

def indicators(m,idx):
    b,v=m.b,m.v
    rates=sorted(m.r)
    def rv(i):
        return sum(math.log(b[j]['close']/b[j-1]['close'])**2 for j in range(i-96,i))
    out={}
    for i in idx:
        prior=bisect_left(rates,b[i]['time'])-1
        out[i]=dict(trend24=b[i-1]['close']>b[i-97]['close'],
            trend7d=b[i-1]['close']>b[i-673]['close'] if i>=673 else None,
            highvol=rv(i)>sum(rv(i-k*96) for k in range(1,8))/7 if i>=769 else None,
            funding_pos=m.r[rates[prior]]>0 if prior>=0 else None,
            volume3=v[i-1]>=3*median(v[i-97:i-1]))
    return out

def exit_at(b,i,trail):
    if i+16>=len(b): return None
    if trail:
        peak=0
        for k in range(i,i+16):
            close=b[k]['close']
            peak=max(peak,close)
            if peak>=1.02*b[i]['open'] and close<=.99*peak:
                return k+1
    return i+16

def remove(values,n):
    return sum(sorted((x for x in values if x>0),reverse=True)[:n])

def account(books,selection,cost,cap=1000.,trail=False):
    """Realized balance minus committed entry notional, no unrealized gains recycled."""
    guard()
    cash=peak=1000.
    positions={}
    closed=[]
    dd=0.
    blocked=pending=early=0
    schedule=defaultdict(list)
    for s,indices in selection.items():
        for i in indices: schedule[i].append(s)
    n=len(next(iter(books.values())).b)
    for i in range(n):
        if not positions and i not in schedule: continue
        for s in list(positions):
            m=books[s]
            k,j,qty,px,paid=positions[s]
            bar=m.b[i]
            now=bar['time']
            paid+=qty*bar['open']*m.r.get(now,0.)
            if j==i:
                events=[(x['time'],x['open'],m.r[x['time']]) for x in m.b[k:i+1] if x['time'] in m.r]
                gross,fees,fund,net=settle(1,qty,m.b[k]['time'],now,px,bar['open'],events,cost)
                if abs(fund+paid)>1e-8: raise ValueError('funding')
                cash+=net
                closed.append(dict(symbol=s,i=k,j=j,entry_ms=m.b[k]['time'],exit_ms=now,qty=qty,
                                   gross=gross,fees=fees,funding=fund,net=net))
                early+=int(i-k<16)
                del positions[s]
            else: positions[s]=(k,j,qty,px,paid)
        new=[s for s in schedule.get(i,[]) if s not in positions]
        if new and i+16>=n:
            pending+=len(new)
            new=[]
        if new:
            locked=sum(q*p*(1+cost/10000)+paid for k,j,q,p,paid in positions.values())
            amount=min(cap,max(0.,cash-locked)/len(new))
            if amount<1e-8: blocked+=len(new)
            else:
                for s in sorted(new):
                    b=books[s].b
                    px=b[i]['open']
                    positions[s]=(i,exit_at(b,i,trail),amount/px,px,0.)
        eq=cash+sum(q*(books[s].b[i]['open']-p)-paid-q*p*cost/10000
                    for s,(k,j,q,p,paid) in positions.items())
        peak=max(peak,eq)
        dd=max(dd,1-eq/peak)
    if positions: raise ValueError('unfinished')
    weekly=defaultdict(float)
    for t in closed:
        weekly[datetime.fromtimestamp(t['entry_ms']/1000,timezone.utc).isocalendar()[:2]]+=t['net']
    total=cash-1000
    if abs(total-sum(weekly.values()))>1e-7: raise ValueError('ledger')
    before=sum(t['net'] for t in closed if t['entry_ms']<START)
    return dict(bps=cost,cap=round(cap,6),trail=int(trail),trades=len(closed),early=early,blocked=blocked,
        pending=pending,net=round(total,6),dd_pct=round(dd*100,6),
        no3=round(total-remove([t['net'] for t in closed],3),6),
        no5weeks=round(total-remove(weekly.values(),5),6),prior305=round(before,6),last60=round(total-before,6)),closed

def run(folder,out):
    guard()
    out.mkdir(exist_ok=True,parents=True)
    with Path(__file__).with_name('inputs.csv').open() as catalog:
        for record in csv.DictReader(catalog):
            guard()
            if hashlib.sha256((folder/record['file']).read_bytes()).hexdigest()!=record['sha256']:
                raise ValueError('input changed')
    books={s:market(folder/(s+'.json')) for s in SYMS}
    base={s:list(signals(m.b,m.v)) for s,m in books.items()}
    report,diagnostics,ledger,inputs=[],[],[],[]
    def record(label,sel,cost,cap=1000.,trail=False):
        result,ts=account(books,sel,cost,cap,trail)
        key='+'.join(sorted(sel))
        report.append(dict(symbol=key,variant=label,**result))
        ledger.extend(dict(run=f'{key}_{label}_{cost}_{cap}_{int(trail)}',**t) for t in ts)
        return ts
    for s,m in books.items():
        info=indicators(m,base[s])
        for cost in (7,14):
            ts=record('base',{s:base[s]},cost)
            record('dynamic',{s:base[s]},cost,trail=True)
            for f in FEATURES:
                record(f,{s:[i for i in base[s] if info[i][f] is True]},cost)
            if cost==7:
                for name,part in [('prior305',[t for t in ts if t['entry_ms']<START]),('last60',[t for t in ts if t['entry_ms']>=START])]:
                    for f in FEATURES:
                        for value in (True,False,None):
                            a=[t['net'] for t in part if info[t['i']][f] is value]
                            diagnostics.append(dict(asset=s,period=name,feature=f,value=str(value),n=len(a),
                                net=round(sum(a),6),mean=round(sum(a)/len(a),6) if a else ''))
        for source in ('spot','perp'):
            guard()
            p=folder/f'{s}_{source}.json'
            v=json.loads(p.read_text())
            if len(v)!=len(m.b) or not all(0<=x<math.inf for x in v): raise ValueError('volume')
            sel={s:list(signals(m.b,v))}
            for cost in (7,14): record('binance_'+source,sel,cost)
        for suffix in ('','_spot','_perp'):
            p=folder/(s+suffix+'.json')
            inputs.append(dict(file=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    for cost in (7,14):
        for cap in (1000.,500.,1000./3):
            for trail in (False,True): record('portfolio',base,cost,cap,trail)
    for name,rows in [('outcomes',report),('diagnostics',diagnostics),('inputs',inputs),('journal',ledger)]:
        save(out/(name+'.csv'),rows)
if __name__=='__main__': run(*map(Path,sys.argv[1:]))
