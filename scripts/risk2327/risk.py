"""Exploratory paired comparisons. No API and no operating accounts."""
import csv,math
from statistics import stdev,mean
from collections import defaultdict
from replay import load,week
from freeze import dates

RULES=('base','phase','vol','both')

def history():
    data={}
    for i in range(6):
        with open(f'opens{i}.csv') as f:
            for c,t,x in csv.reader(f):
                assert (c,t) not in data and t<'2027' and 0<float(x)<math.inf
                data[c,t]=float(x)
    return data

def ratio(side,trend):
    return 0 if side*trend>.05 else 1 if side*trend<-.05 else .5

def risk(pos,returns):
    daily=[sum(p*r for p,r in zip(pos,day,strict=True)) for day in zip(*returns,strict=True)]
    return math.sqrt(5)*stdev(daily)

def size(legs,returns,trend):
    side=legs[1][1]
    assert all(l[1]==side for l in legs[1:])
    if any(stdev(x)==0 for x in returns):
        raise ValueError('zero leg volatility')
    shapes={}
    target=10.
    for rule in RULES:
        h=ratio(side,trend) if rule in ('phase','both') else 1
        alt=[side*(1/stdev(x) if rule in ('vol','both') else min(900,10/l[2]))
             for l,x in zip(legs[1:],returns[1:],strict=True)]
        pos=[-h*sum(alt),*alt]
        sd=risk(pos,returns)
        if sd<1e-12:
            raise ValueError('zero portfolio volatility')
        shapes[rule]=[p/sd for p in pos]
        target=min(target,1000/sum(map(abs,shapes[rule])))
    for rule,w in shapes.items():
        shapes[rule]=[p*target for p in w]
        assert math.isclose(risk(shapes[rule],returns),target,abs_tol=1e-8)
        assert sum(map(abs,shapes[rule]))<=1000.000001
    return shapes,target

def prepare():
    data=history()
    groups=defaultdict(list)
    audit=[]
    for d,legs in load():
        block='early' if d<'2024' else 'late'
        direction='long' if legs[1][1]==1 else 'short'
        record=dict(day=d,block=block,side=direction,alts=len(legs)-1,reason='',btc30='',hedge='',target='')
        audit.append(record)
        times=dates(d)
        coins=['BTCUSDT']+[l[0] for l in legs]
        missing=[c for c in coins if any((c,t) not in data for t in times)]
        if missing:
            record['reason']='missing '+' '.join(missing)
            continue
        trend=data['BTCUSDT',times[-1]]/data['BTCUSDT',times[0]]-1
        returns=[[data[c,b]/data[c,a]-1 for a,b in zip(times,times[1:])] for c in coins[1:]]
        try:
            positions,target=size(legs,returns,trend)
        except ValueError as exc:
            record['reason']=str(exc)
            continue
        record.update(btc30=trend,hedge=ratio(legs[1][1],trend),target=target)
        groups[block,direction].append((d,legs,positions))
    return groups,audit

def account(rows,rule,fee,skip=()):
    cash=peak=1000.
    dd=0.
    log={}
    for d,legs,positions in rows:
        if d in skip: continue
        path,parts=week(cash,legs,positions[rule],fee)
        for x in path:
            peak=max(peak,cash+x)
            dd=max(dd,1-(cash+x)/peak)
        cash+=path[-1]
        log[d]=dict(net=path[-1],**parts)
    assert log
    sums={k:sum(l[k] for l in log.values()) for k in ('fees','paid','nominal','net')}
    assert math.isclose(cash-1000,sums['net'],abs_tol=1e-8)
    return dict(n=len(log),dd=100*dd,**sums),log

def study():
    groups,audit=prepare()
    assert len(groups)==4
    results=[]
    for (block,side),rows in sorted(groups.items()):
        for rule in RULES:
            row=dict(block=block,side=side,rule=rule)
            for mult in (1,2):
                full,log=account(rows,rule,.001*mult)
                skip=sorted(log,key=lambda d:-log[d]['net'])[:5]
                trimmed=account(rows,rule,.001*mult,skip)[0]['net'] if len(log)>5 else None
                if mult==1: row.update(full,ex5=trimmed)
                else: row.update(double=full['net'],stress=trimmed)
            if rule=='base': ref=row
            row['pass_block']=(rule!='base' and row['n']>=12 and row['net']>max(0,ref['net'])
                               and row['dd']<=ref['dd'] and row['stress']>0)
            results.append(row)
    for r in results:
        r['candidate']=all(x['pass_block'] for x in results if (x['rule'],x['side'])==(r['rule'],r['side']))
    return results,audit

if __name__=='__main__':
    for name,rows in zip(('results','coverage'),study()):
        with open(name+'.csv','w') as f:
            w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
            w.writeheader()
            for row in rows:
                w.writerow({k:round(v,8) if isinstance(v,float) else v for k,v in row.items()})
