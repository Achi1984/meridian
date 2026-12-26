"""Frozen individual filters for the M19.183 sideways sleeve. Research only."""
from collections import defaultdict
import csv,math,sys
from fractions import Fraction
from pathlib import Path
import panel200,study195 as prior
from study195 import core,DAY,guard,write,phases185
from short125 import STEP

MODES=('196','197','198','199')

def decide(fast,coin,prices):
    if fast not in ('bear','bull','sideways') or len(prices)!=5 or coin not in prices:
        raise ValueError('incomplete decision')
    last={}
    for s,values in sorted(prices.items()):
        a,b,c=map(lambda x:Fraction(str(x)),values)
        if min(a,b,c)<=0:
            raise ValueError('price')
        last[s]=c/b
        if s==coin:
            bounce=c>b and c*a>b*b
    median=sorted(last.values())[2]
    return (fast!='bear',bounce,median>1 and last[coin]>median,
            max(last,key=last.get),min(last,key=last.get))

def pair(row,hi,lo,returns):
    if hi==lo:
        raise ValueError('flat cross-section')
    a,b=returns[hi],returns[lo]
    return row[0],row[1],(a[0]+b[2])/2,(a[1]+b[3])/2,hi+'/'+lo

def future(t,slow,stop):
    if t+7*DAY>=stop:
        return None
    return any(slow[t+i*DAY]=='bear' for i in range(1,8))

def evaluate(root,slow,fast,data,check=None):
    prev={}
    with Path(__file__).with_name('scores195.csv').open() as f:
        for r in csv.DictReader(f):
            prev[r['venue'],r['period'],int(r['bp']),r['mode']]=r
    scores,detail,diagnosis=[],[],[]
    loaded=None
    dummy=defaultdict(lambda:dict(b=False,v=False,sigma=defaultdict(float)))
    for key,algo,changes,long,sat,shorts,audit in data:
        v,p,bp=key.values()
        if loaded!=v:
            panel=panel200.build(root,v)
            loaded=v
        stop=prior.old.END if v=='early' else prior.new.END
        variants={k:[] for k in MODES}
        full=p in ('2022-23','2024-26')
        for r in sat:
            t=r[0]-STEP
            if slow[t]=='bull':
                for rows in variants.values():
                    rows.append(r)
                continue
            if slow[t]!='sideways' or t%DAY or r[1]-r[0]!=DAY:
                raise ValueError('sideways')
            prices,returns=panel[t]
            coin=r[4]
            if any(abs(x-y)>1e-12 for x,y in zip(r[2:4],returns[coin][:2])):
                raise ValueError('control fill')
            flags=decide(fast[t],coin,prices)
            if full and bp==14 and check:
                check(fast[t],coin,prices,flags)
            for k,active in zip(MODES[:3],flags[:3]):
                if active:
                    variants[k].append(r)
            pr=pair(r,*flags[3:],returns)
            variants['199'].append(pr)
            if full and bp==14:
                detail.append(dict(venue=v,t=t,coin=coin,fast=fast[t],keep196=flags[0],
                    keep197=flags[1],keep198=flags[2],pair=pr[4],r7=r[2],r14=r[3],
                    pair7=pr[2],pair14=pr[3],bear_next7=future(t,slow,stop)))
        def ledger(rows,mode='algo_long'):
            return core.ledger(dict(algo=algo,long=rows),changes,bp,mode,dummy,False)
        books={'algo':ledger([],'algo'),'algo_long':ledger(long),'183':ledger(sat)}
        books.update({k:ledger(rows) for k,rows in variants.items()})
        for mode,(trades,j,n,c) in books.items():
            row=dict(**key,mode=mode,n=n,conflicts=c,**prior.metrics(trades,books))
            if mode in prior.REFS:
                ref=prev[v,p,bp,mode]
                for field in ('n','conflicts','net','dd_pct','ex5'):
                    if row[field] is None and not ref[field]:
                        continue
                    if abs(float(ref[field])-row[field])>1e-6:
                        raise ValueError('drift')
                continue
            scores.append(row)
    for v in ('early','Binance','OKX'):
        for k in MODES[:3]:
            for active in (False,True):
                group=[r for r in detail if r['venue']==v and r['keep'+k]==active]
                valid=[r for r in group if r['bear_next7'] is not None]
                diagnosis.append(dict(venue=v,mode=k,kept=active,n=len(group),complete=len(valid),
                    bear7=sum(r['bear_next7'] for r in valid),losses=sum(r['r14']<0 for r in group),
                    net_fixed_500=500*math.fsum(r['r14'] for r in group)))
    gates=[]
    for mode in MODES:
        tests=[r for r in scores if r['mode']==mode and r['period'] in ('2022-23','2024-26','2024-25','2026')]
        if len(tests)!=14:
            raise ValueError('coverage')
        gates.append(dict(mode=mode,tests=len(tests),**{k:sum(r['pass_'+k] for r in tests) for k in prior.REFS},
            accepted=all(r['pass_'+k] for r in tests for k in prior.REFS)))
    for name,rows in [('scores',scores),('detail',detail),('diagnosis',diagnosis),('gates',gates)]:
        write(name+'200.csv',rows)

def run(root,check=None):
    slow,fast=phases185.build(root)
    evaluate(root,slow,fast,prior.runs(root,slow,fast),check)

if __name__=='__main__':
    run(Path(sys.argv[1]))
