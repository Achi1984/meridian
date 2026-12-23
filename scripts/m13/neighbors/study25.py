"""Offline dated research. Run from this directory. No account or network access."""
import sys,csv,hashlib,gzip,json,math
from pathlib import Path
from types import SimpleNamespace
from datetime import date,timedelta
from collections import Counter,defaultdict
import numpy as np
from engine import simulate
from jobs import jobs
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'regime'))
from portfolio import prepare,write

def change(points,exit_minute):
    if exit_minute is None: return None
    end=((exit_minute-6)//5)*5
    if end<15: return None
    a,b=points.get(end-15),points.get(end)
    if not all(x is not None and math.isfinite(x) and x>0 for x in (a,b)): return None
    return (b/a-1)*100

def build(r,daily):
    if 'bars' not in r: return 'source'
    c,d,age=r['coin'],date.fromisoformat(r['day']),r['age']
    side=1 if age==90 else -1
    try:
        prior=np.array([daily[c,d-timedelta(days=i)] for i in range(15,0,-1)])
        x=daily[c,d]
    except KeyError: return 'daily'
    vol=float(np.clip(2*np.std(prior[1:]/prior[:-1]-1,ddof=1),.08,.30))
    a=np.asarray(r['bars'])
    if not len(a) or a.ndim!=2 or a.shape[1]!=4 or a[0,0]!=x: return 'bars'
    level=1-side*vol
    hits=np.flatnonzero(a[:,2]<=x*level*(1+1e-13) if side==1 else a[:,1]>=x*level*(1-1e-13))
    t=int(hits[0])+1 if len(hits) else 7200
    if len(a)<t or not np.isfinite(a[:t]).all() or a[:t].min()<=0: return 'bar gap'
    y=a[t,0] if t<len(a) else daily.get((c,d+timedelta(days=t//1440))) if t%1440==0 else None
    if not y or not math.isfinite(y) or y<=0: return 'exit missing'
    p=np.r_[a[:t,0],y]/x
    stop=(t,p[-1],'time')
    if len(hits):
        stop=(t,(min if side==1 else max)(level,p[t-1],p[t]),'stop')
    rates=r['rates']
    if not rates or rates[0][0]!=0: return 'funding bounds'
    paid=np.zeros(t+1)
    for prev,(m,gap,rate,mark) in zip(rates,rates[1:]):
        if prev[0]>=t: break
        if gap not in (1,2,4,8) or m-prev[0]!=60*gap: return 'funding gap'
        if m>t: break
        if not mark or mark<=0 or not math.isfinite(mark*rate): return 'funding mark'
        paid[m]=rate*mark/x
    if rates[-1][0]<t and t-rates[-1][0]>=60: return 'funding end'
    hit=np.flatnonzero(side*(a[:t,3]-x*(1+side*vol))>=0)
    part=int(hit[0])+2 if len(hit) and hit[0]+2<7200 else None
    return SimpleNamespace(coin=c,day=d,side=side,price=p,funding=paid.cumsum(),vol=vol,
                           stop=stop,part=part,alarm=None,oi=None)

def inputs(root,ref=None):
    wanted=set(jobs(root))
    with open('jobs.csv') as f: assert wanted=={(c,d,int(a)) for c,d,a in csv.reader(f)}
    signals,daily,bear,times,_=prepare(root)
    base={(s.coin,str(s.day)):s for s in signals if bear[s.coin]}
    need={(c,date.fromisoformat(d)+timedelta(days=k)) for c,d,a in wanted for k in range(-31,6)}
    for i in range(8):
        with (root/f'days{i}.csv').open() as f:
            for c,d,x,_,v in csv.reader(f):
                if d=="missing": continue
                key=c,date.fromisoformat(d)
                if key in need and float(v)>0: daily[key]=float(x)
    cohorts=defaultdict(list)
    misses=[]; audit=[]
    patches={}
    for prefix in ('neighbor_oi','neighbor_extra'):
        for i in range(8):
            with gzip.open(root/f'{prefix}{i}.gz','rt') as f:
                for r in map(json.loads,f): patches[r['coin'],r['day']]=r
    for i in range(8):
        with gzip.open(root/f'neighbor{i}.gz','rt') as f:
            for r in map(json.loads,f):
                c,d,a=r['coin'],r['day'],r['age']
                wanted.remove((c,d,a))
                if a==60 or r['errors']: r=patches.pop((c,d))
                if a==60:
                    s=base.pop((c,d),None)
                    if s is None:
                        misses.append(dict(coin=c,day=d,age=a,error='outside #2354'))
                        continue
                    s.side=-1
                    s.stop=s.stops['vol']
                    s.alarm,s.part=times[c]
                    points={int(k):v for k,v in r['oi'].items()}
                    s.oi=change(points,s.alarm)
                    if ref:
                        for m in set([s.alarm,*range(31,7200,5)]):
                            end=(m-6)//5*5 if m is not None else -1
                            pair={k:points[k] for k in (end-15,end) if k in points}
                            v,w=change(points,m),ref(pair,m)
                            assert (v is None and w is None) or math.isclose(v,w,abs_tol=1e-8)
                    eligible=s.alarm is not None and s.alarm<min(s.stop[0],s.part or 7200)
                    audit.append(dict(coin=c,day=d,points=len(points),error_days=len(r['errors']),
                          alarm=s.alarm,eligible=eligible,oi_pct=s.oi))
                else:
                    s=build(r,daily)
                    if isinstance(s,str):
                        misses.append(dict(coin=c,day=d,age=a,error=s))
                        continue
                cohorts[a].append(s)
    assert not wanted and not base
    assert any(r['oi_pct'] is not None for r in audit)
    write('oi.csv',audit)
    if misses: write('excluded.csv',misses)
    return cohorts,daily

def run(cohorts,daily):
    with open('../regime/accounts.csv') as f:
        baseline={(r['block'],int(r['bp'])):r for r in csv.DictReader(f) if r['mode']=='MP'}
    split=date(2024,1,1)
    rows=[]
    for name,ages,mode in [('S55',[55],'plain'),('S60',[60],'plain'),('S65',[65],'plain'),
                           ('temporary',[60],'reduce'),('withOI',[60],'oi'),('L90',[90],'plain'),
                           ('joint',[60,90],'plain')]:
        cases=[s for age in ages for s in cohorts[age]]
        lookup={(s.coin,s.day):s for s in cases}
        group=[]
        for block,b in [('full',cases),('early',[s for s in cases if s.day+timedelta(days=5)<split]),
                        ('late',[s for s in cases if s.day>=split])]:
            for bp in (10,20):
                v,tr=simulate(b,daily,bp,mode)
                if name=='S60':
                    for k in ('n','net','dd_pct','ex5','worst','max_margin'):
                        assert abs(float(baseline[block,bp][k])-v[k])<1e-7,(k,v)
                for t in tr:
                    s=lookup[t['coin'],t['day']]
                    t['oi_pct']=s.oi if t['reduced'] is not None else None
                    verify(t,s,bp)
                group.append(dict(name=name,block=block,bp=bp,available=len(b),**v,
                    longs=sum(t['side']==1 for t in tr),long_net=sum(t['net'] for t in tr if t['side']==1),
                    **{k:sum(t[k] is not None for t in tr) for k in ('partial','reduced','restored')}))
                if block=='full' and bp==10 and tr: write('ledger_'+name+'.csv',tr)
        ok=all(t['n']>=50 and t['net']>0 and not t['halted'] and not t['liquidations'] and
               (t['bp']==10 or t['ex5']>0) for t in group)
        rows.extend(dict(r,passes=ok) for r in group)
    write('trials.csv',rows)

def verify(t,s,bp):
    qty=1.;gross=carry=0.;turnover=1.;start=0
    for event in ('reduced','restored','partial','end'):
        m=t['minutes'] if event=='end' else t[event]
        if m is None: continue
        x=s.stop[1] if event=='end' and t['reason']=='stop' else s.price[m]
        gross+=qty*s.side*(x-s.price[start])
        carry-=qty*s.side*(s.funding[m]-s.funding[start])
        change_qty=-qty if event=='end' else (.5 if event=='restored' else -.5)
        turnover+=abs(change_qty)*x
        qty+=change_qty
        start=m
    assert abs(t['fees']-turnover*bp/10000*t['amount'])<1e-7
    assert abs(t['funding']-carry*t['amount'])<1e-7
    assert abs(t['net']-((gross+carry)*t['amount']-t['fees']-t['penalty']))<1e-7

if __name__=='__main__':
    ref=None
    if len(sys.argv)>2:
        sys.path.insert(0,sys.argv[2])
        from reference import change as ref
    root=Path(sys.argv[1])
    for line in Path('neighbor.sha256').read_text().splitlines():
        sha,name=line.split()
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==sha
    run(*inputs(root,ref))
