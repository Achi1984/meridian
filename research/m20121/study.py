"""Fixed protocol #2950. Signal calculations are independent of ex-post labels."""
from collections import defaultdict
from statistics import median
from pathlib import Path
import math,sys
import engine,replay,features126
from gate96 import metrics
from features91 import spot,features
from trades81 import rounded
from ledger131 import book
from engine import save,day

NAMES=('asset','acceleration','btc','excess','volume_ratio')


def choose(path):
    if not path:
        raise ValueError('empty path')
    armed=False
    for i,(net,feature) in enumerate(path):
        if not math.isfinite(net):
            raise ValueError('net')
        if not armed:
            armed=net>=.01
        elif net<=.005 and feature is not None and all(math.isfinite(x) for x in feature):
            _,acc,_,excess,volume=feature
            if excess<=0 and (acc<0 or volume<1):
                return min(i+1,len(path)-1)
    return len(path)-1


def describe(rows):
    groups=defaultdict(list)
    for r in rows:
        if r['activation'] is not None:
            groups[r['era'],r['bp'],r['continuation']].append(r)
    for (era,bp,cont),g in sorted(groups.items()):
        valid=[x for x in g if x['asset'] is not None]
        rec=dict(era=era,bp=bp,continuation=cont,n=len(g),valid=len(valid),
                 earlier=sum(x['sold']<x['end'] for x in g))
        for name in NAMES:
            rec[name]=median(x[name] for x in valid) if valid else None
        yield rec


def analyze(root,case,lookup,btc,panel):
    era,bp,algo,long,changes=case
    ref=engine.simulate(*case,'fixed')[0]
    keys={(r['sleeve'],r['entry']) for r in ref}
    algo=[r for r in algo if ('algo',r[0]) in keys]
    long=[r for r in long if ('long',r[0]) in keys]
    weights={r[0]:replay.weight(replay.btc_window(btc,r[0])) for r in algo+long}
    allowed,control,dynamic,details={},{},{},[]
    for row in long:
        t,end,_,_,s=row
        key=t,s
        allowed[key]=features(s,t,*panel)['passed']
        marks=replay.path_returns(root,era,bp,row)
        path=[(v,lookup(s,ts)) for ts,v in marks]
        control[key]=marks[replay.exit_index([v for _,v in marks])]
        idx=choose(path)
        dynamic[key]=marks[idx]
        start=next((i for i,(ts,v) in enumerate(marks) if t<ts<end and v>=.01),None)
        at,value=marks[start] if start is not None else (None,None)
        fv=path[start][1] if start is not None else None
        details.append(dict(era=era,bp=bp,symbol=s,entry=t,end=end,activation=at,
                            continuation=None if at is None else marks[-1][1]>value,
                            original=marks[-1][1],sold=marks[idx][0],new=marks[idx][1],
                            marks=len(path),missing=sum(f is None for v,f in path),
                            **dict(zip(NAMES,fv or (None,)*5))))
    return (era,bp,algo,long,changes),weights,allowed,control,dynamic,details


def run(root,terms,prices,out):
    panel=spot(root)
    lookup=features126.build(root)
    btc=replay.load_btc(prices)
    scores,detail,impacts=[],[],[]
    for original in engine.inputs(terms):
        case,w,allowed,control,dynamic,rows=analyze(root,original,lookup,btc,panel)
        detail.extend(rows)
        era,bp=case[:2]
        for defensive in (False,True):
            base='defensive' if defensive else 'fixed'
            baseline={}
            for name,exits,fraction in [('hold',{},0),('static',control,1),('dynamic',dynamic,1),('half',dynamic,.5)]:
                trades=book(case,defensive,w,allowed,exits,fraction)
                if name in ('hold','static'):
                    mode=base if name=='hold' else 'defensive_exit' if defensive else 'exit'
                    if trades!=replay.book(case,mode,w,allowed,control):
                        raise ValueError('previous ledger mismatch')
                save(out/f'{base}_{era}_{bp}_{name}.csv',trades)
                by=defaultdict(list)
                for x in trades:
                    if x['sleeve']=='long':
                        by[x['entry']].append(x)
                if name=='hold':
                    ref=by
                if set(ref)!=set(by):
                    raise ValueError('replacement')
                effects=[]
                for t,sales in by.items():
                    r=ref[t][0]
                    if any(x['exit']<r['exit'] for x in sales):
                        delta=sum(x['pnl'] for x in sales)/sum(x['size'] for x in sales)*r['size']-r['pnl']
                        effects.append((r['pnl'],delta))
                for scope in ('rotation','pair'):
                    v=metrics(root,era,bp,name,scope,trades)
                    if name=='hold':
                        baseline[scope]=v['net']
                    delta=v['net']-baseline[scope]
                    scores.append(dict(base=base,**v,delta=delta,
                                   pass_case=delta>0 and v['net']>0 and v['without5weeks']>0 and v['dd15_pct']<15))
                impacts.append(dict(era=era,bp=bp,base=base,mode=name,n=len(by),changed=len(effects),
                    improved=sum(d>0 for p,d in effects),worse=sum(d<0 for p,d in effects),
                    winner_delta=sum(d for p,d in effects if p>0),loser_delta=sum(d for p,d in effects if p<0),
                    resize=delta-sum(d for p,d in effects),delta=delta))
    save(out/'outcomes.csv',rounded(scores))
    save(out/'effects.csv',rounded(impacts))
    save(out/'conditions.csv',rounded(describe(detail)))
    save(out/'paths.csv',detail)


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
