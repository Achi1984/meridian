"""Offline only. Protocol #2761."""
import math,csv,sys
from collections import defaultdict
from pathlib import Path
import study180 as core
import early170,study165,historical185 as old,bridge190 as new
import study185,daily175,sideways180,phases185,short195,diagnostics195
from history import guard
from phase130 import DAY
from portfolio120 import write
REFS=('algo','algo_long','183')

def warn(t,rows):
    guard(t)
    return math.fsum(r for end,r in rows if t-28*DAY<=end<t)<0

def merge(a,b):
    rows=sorted(a+b)
    if any(x[1]>y[0] for x,y in zip(rows,rows[1:])):
        raise ValueError('overlap')
    return rows

def runs(root,slow,fast):
    core.frozen(root)
    early,features,prices=early170.panel(root)
    recent,_,_,decisions,px,_=core.prepare(root)
    start=old.START+28*DAY
    cut=1672531200000
    periods=[('2022-23',start,old.END),('2022',start,cut),('2023',cut,old.END)]
    for v in ('early','Binance','OKX'):
        if v=='OKX':
            long,side=daily175.signals(root)[0],sideways180.signals(root,slow)
        else:
            long,side=(old if v=='early' else new).signals(root,slow)
        short,audit=short195.signals(root,slow,v)
        for period,a,b in (periods if v=='early' else core.PERIODS):
            b=min(b,new.END)
            def within(rows):
                return [r for r in rows if a<=r[0]<r[1]<b]
            sat=study185.route(dict(long=within(long),sideways=within(side)),slow,fast,183)
            for bp in (7,14):
                if v=='early':
                    algo,changes=study165.terms(within(early),'ALGO',features,prices,bp,'153',set())
                else:
                    algo=within(recent['ALGO'])
                    changes={}
                    for t,*_ in algo:
                        _,f=core.decision(*decisions['ALGO',t],153)
                        if f:
                            changes[t]=(*px['ALGO',t,bp,f],f)
                yield dict(venue=v,period=period,bp=bp),algo,changes,within(long),sat,within(short),audit

def metrics(trades,books):
    out={}
    for k in REFS:
        baseline=books[k][0]
        omit=core.top5(core.weekly(baseline))
        s=core.summarize(trades,omit)
        out['pass_'+k]=core.qualifies(s,core.summarize(baseline,omit))
        out['ex_'+k]=s['common']
    return dict(net=s['total'],ex5=s['own'],dd_pct=s['dd_pct'],**out)

def analyze(slow,data,check=None):
    prev={}
    for file in ('early185.csv','scores190.csv'):
        with Path(__file__).with_name(file).open() as f:
            for r in csv.DictReader(f):
                prev[r.get('venue','early'),r['period'],int(r['bp']),r['mode']]=r
    scores,parts,warning,joint,detail=[],[],[],[],[]
    dummy=defaultdict(lambda:dict(b=False,v=False,sigma=defaultdict(float)))
    for key,algo,changes,long,sat,shorts,audit in data:
        bp=key['bp']
        idx=2 if bp==7 else 3
        shadow=[(r[1],r[idx]) for r in sat]
        flags=[warn(r[0],shadow) for r in sat]
        if check:
            check(key,audit,sat,shadow,flags)
        keep=[r for r,f in zip(sat,flags) if not f]
        for flag in (False,True):
            subset=[r[idx] for r,f in zip(sat,flags) if f==flag]
            warning.append(dict(**key,alert=flag,n=len(subset),losses=sum(x<0 for x in subset),
                                per_500=500*math.fsum(subset)))
        def ledger(rows,mode='algo_long'):
            return core.ledger(dict(algo=algo,long=rows),changes,bp,mode,dummy,False)
        books={'algo':ledger([],'algo'),'algo_long':ledger(long),'183':ledger(sat),
               '193':ledger(shorts,'long'),'194':ledger(keep),'195':ledger(merge(sat,shorts))}
        joint.append(dict(**key,**diagnostics195.stats(books['183'][0],books['193'][0])))
        for mode,(trades,j,n,c) in books.items():
            row=dict(**key,mode=mode,n=n,conflicts=c,**metrics(trades,books))
            if mode in REFS:
                ref=prev[key['venue'],key['period'],bp,mode]
                for field in ('n','conflicts','net','dd_pct','ex5'):
                    if row[field] is None and not ref[field]:
                        continue
                    if abs(float(ref[field])-row[field])>1e-6:
                        raise ValueError((key,mode,field))
            scores.append(row)
            if mode in ('183','195'):
                groups=defaultdict(list)
                for x in j:
                    name='core' if x['sleeve']=='algo' else slow[x['entry']//DAY*DAY]
                    groups[name,x['symbol']].append(x)
                totals=defaultdict(list)
                for (name,symbol),items in sorted(groups.items()):
                    amount=math.fsum(i['pnl'] for i in items)
                    totals[name].append(amount)
                    detail.append(dict(**key,mode=mode,phase=name,symbol=symbol,
                        entries=len({i['entry'] for i in items}),net=amount))
                agg={k:math.fsum(totals[k]) for k in ('core','bull','sideways','bear')}
                if abs(math.fsum(agg.values())-row['net'])>1e-7:
                    raise ValueError('reconciliation')
                parts.append(dict(**key,mode=mode,**agg,net=row['net']))
    gates=[]
    for mode in ('194','195'):
        tests=[r for r in scores if r['mode']==mode and r['period'] in ('2022-23','2024-26','2024-25','2026')]
        if len(tests)!=14:
            raise ValueError('incomplete')
        gates.append(dict(mode=mode,tests=len(tests),**{k:sum(r['pass_'+k] for r in tests) for k in REFS},
                          accepted=all(r['pass_'+k] for r in tests for k in REFS)))
    for name,rows in [('scores',scores),('parts',parts),('detail',detail),('warning',warning),('joint',joint),('gates',gates)]:
        write(name+'195.csv',rows)

def run(root,check=None):
    slow,fast=phases185.build(root)
    analyze(slow,runs(root,slow,fast),check)

if __name__=='__main__':
    run(Path(sys.argv[1]))
