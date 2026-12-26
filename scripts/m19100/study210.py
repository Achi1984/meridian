"""Fixed protocol #2773. No live data or runtime changes."""
import csv,math,sys
from pathlib import Path
from datetime import datetime,timezone
from collections import defaultdict
import study180 as core, study195, study205, diagnostics195
from history import guard
from portfolio120 import write
from weeks import summarize,weekly,top5
from study145 import qualifies
from panel205 import SYMBOLS

HERE=Path(__file__).parent
BASE=('algo','algo_long','183','198')
TREND=('DOGE','SOL','six')
FULL=('2022-23','2024-26')
GATE=FULL+('2024-25','2026')

def inputs():
    ref={}
    for file in ('scores195.csv','scores200.csv'):
        with (HERE/file).open() as f:
            for r in csv.DictReader(f):
                ref[r['venue'],r['period'],int(r['bp']),r['mode']]=r
    with (HERE/'detail200.csv').open() as f:
        keep={(r['venue'],int(r['t']),r['coin']):r['keep198']=='True' for r in csv.DictReader(f)}
    return ref,keep

def group(books,s,p,bp):
    symbols=SYMBOLS if s=='six' else (s,)
    return sorted((t,v/len(symbols)) for coin in symbols for t,v in books[coin,p,bp])

def account(algo,sat,changes,bp,mode,features,limit,half=False):
    factor=2 if half else 1
    left=[(*r[:4],factor*r[4],*r[5:]) for r in algo]
    trades,j,n,c=core.ledger(dict(algo=left,long=sat),changes,bp,
        'algo' if mode=='algo' else 'algo_long',features,limit)
    for x in j:
        if x['sleeve']=='algo':
            lots=x['size']/factor/next(r[4] for r in algo if r[0]==x['entry'])/10
            if abs(lots-round(lots))>1.e-7:
                raise ValueError('lot')
    return [(t,v/factor) for t,v in trades]

def periods(p):
    _,a,b=next(x for x in study205.WINDOWS if x[0]==p)
    for y in range(2022,2027):
        for m in range(1,13):
            start=int(datetime(y,m,1,tzinfo=timezone.utc).timestamp()*1000)
            end=int(datetime(y+1,m,1,tzinfo=timezone.utc).timestamp()*1000)
            if a<=start<end<=b:
                yield f'{y}-{m:02}',start,end

def rolling(key,book):
    for date,start,end in periods(key['period']):
        trades=[(t,x) for t,x in book if start<=t<end]
        s=summarize(trades,())
        yield dict(**key,start=date,net=s['total'],ex5=s['own'],weeks=s['weeks'])

def score(book,refs):
    row={}
    for name,base in refs.items():
        omit=top5(weekly(base))
        s=summarize(book,omit)
        row['pass_'+name]=qualifies(s,summarize(base,omit))
        row['ex_'+name]=s['common']
    return dict(net=s['total'],ex5=s['own'],closed_dd=s['dd_pct'],**row)

def analyze(slow,data,features,books):
    guard()
    ref,keep=inputs()
    scores,windows,coverage=[],[],[]
    for key,algo,changes,long,sat,_,_ in data:
        v,p,bp=key['venue'],key['period'],key['bp']
        side198=[r for r in sat if slow[r[0]//core.DAY*core.DAY]=='bull'
                 or keep[v,r[0]//core.DAY*core.DAY,r[4]]]
        streams=dict(algo=[],algo_long=long,**{'183':sat,'198':side198})
        def run(k,limited,half=False):
            return account(algo,streams[k],changes,bp,k,features,limited,half)
        original={k:run(k,False) for k in BASE}
        trends={s:group(books,s,p,bp) for s in TREND}
        for k in BASE:
            s=summarize(original[k],())
            prior=ref[v,p,bp,k]
            for field,name in [('net','total'),('ex5','own'),('dd_pct','dd_pct')]:
                if s[name] is None and not prior[field]:
                    continue
                if abs(float(prior[field])-s[name])>1e-6:
                    raise ValueError(('control',key,k,field))
            limited=run(k,True)
            half=run(k,True,True)
            variants={'original':original[k],'atr':limited}
            variants.update({s:sorted(half+[(t,x/2) for t,x in rows]) for s,rows in trends.items()})
            refs=dict(algo=original['algo'],rotation=original['183'],own=original[k],atr=limited)
            for name,rows in variants.items():
                tag=dict(**key,base=k,variant=name)
                scores.append(dict(**tag,**score(rows,refs)))
                if p in FULL:
                    windows.extend(rolling(tag,rows))
            if p in FULL:
                for s in (*SYMBOLS,'six'):
                    bench=group(books,s,p,bp)
                    stats=diagnostics195.stats(limited,bench)
                    losses={w for w,q in weekly(limited).items() if q<0}
                    w=weekly(bench)
                    stats['ex5_on_loss']=math.fsum(w.get(i,0.) for i in losses-set(top5(w)))
                    coverage.append(dict(**key,base=k,symbol=s,**stats))
    gates=[]
    for base in BASE:
        for name in ('atr',*TREND):
            vals=[r for r in scores if r['period'] in GATE and r['base']==base and r['variant']==name]
            if len(vals)!=14:
                raise ValueError('incomplete')
            labels=['algo','rotation','own']+(['atr'] if name!='atr' else [])
            gates.append(dict(base=base,variant=name,n=len(vals),
                **{l:sum(r['pass_'+l] for r in vals) if l in labels else None for l in ('algo','rotation','own','atr')},
                accepted=all(r['pass_'+l] for r in vals for l in labels)))
    write('scores210.csv',scores)
    write('joint210.csv',coverage)
    write('gates210.csv',gates)
    for venue in ('early','Binance','OKX'):
        write('rolling_'+venue+'210.csv',[r for r in windows if r['venue']==venue])
    out=[]
    for r in scores:
        if r['period'] not in FULL:
            continue
        sub=[x for x in windows if all(x[k]==r[k] for k in ('venue','bp','base','variant'))]
        out.append(dict(**{k:r[k] for k in ('venue','bp','base','variant')},n=len(sub),
            positive=sum(x['net']>0 for x in sub),worst=min(x['net'] for x in sub),
            defined=sum(x['ex5'] is not None for x in sub),
            ex5_positive=sum((x['ex5'] or 0)>0 for x in sub)))
    write('windows210.csv',out)

def run(root,check=None):
    import trend210,volatility210
    slow,fast=study195.phases185.build(root)
    analyze(slow,study195.runs(root,slow,fast),volatility210.build(root,check),trend210.generate(root))

if __name__=='__main__':
    run(Path(sys.argv[1]))
