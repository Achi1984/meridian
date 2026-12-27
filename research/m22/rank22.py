"""M22.11–20. Consolidate pinned historical experiments by protocol."""
import csv
from collections import defaultdict
from hashlib import sha256
from io import StringIO
from itertools import product
from math import isfinite
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
PINS={
    'm21/historical.csv':'6c4764729a81c19682899db96742657461add70bd2b9905f62af484c83d51a62',
    'm21/scores.csv':'c0eafda401c959c13f80ee348abeb44db75839662c337083a7ab0b03d3b3678a',
    'm2151/scores.csv':'515158329e5eeb32e5405cce4ed9a538766b2ff16e6b274c46f1a3688683981a',
    'm21101/scores.csv':'33cbeb6e20ed48a30cc1321e2b8d7e245cce4222984f3ae040a1e0ff697f350a',
    'm21151/scores.csv':'6aaf81098dcc418041d5bd970b3222403c7c012ff977ff720015e04f4adb147d',
}
MONTHS={'early':48,'late':83}
FIELDS=('group rank model currency cases min_calmar min_cagr_pct min_net max_dd_pct '
        'min_without5weeks max_missing early_7 early_14 late_7 late_14 source '
        'control passed min_without5months min_low_pp min_block_pp').split()


def read(path):
    data=(ROOT/path).read_bytes()
    if sha256(data).hexdigest()!=PINS[path]:
        raise ValueError('archive mismatch '+path)
    return list(csv.DictReader(StringIO(data.decode())))


def num(x):
    v=float(x)
    if not isfinite(v):
        raise ValueError('nonfinite')
    return v


def grid(rows,expanded=False):
    expected=set(product(MONTHS,(1,2),(2,3),(1,2))) if expanded else {
        (era,mult,lag,lag-1) for era,mult,lag in product(MONTHS,(1,2),(2,3))}
    data={}
    for r in rows:
        lag=int(r['signal_lag' if expanded else 'lag'])
        key=(r['era'],int(r['mult']),lag,int(r['core_open']) if expanded else lag-1)
        if key not in expected or int(r.get('months',MONTHS[key[0]]))!=MONTHS[key[0]]:
            raise ValueError(('case',key))
        expected.remove(key)
        data[key]=r
    if expected:
        raise ValueError('missing cases')
    return data


def reconcile(left,right,fields):
    for k,r in left.items():
        for a,b in fields:
            if abs(num(r[a])-num(right[k][b]))>1e-7:
                raise ValueError(('duplicate mismatch',k,a,b))


def aggregate(group,model,control,source,rows):
    vals=list(rows.values())
    def numbers(name):
        return [num(r[name]) for r in vals]
    ret,dd=numbers('cagr_pct'),numbers('dd_pct')
    out=dict(group=group,model=model,control=control,currency='USD',cases=len(vals),
             source=source,min_calmar=min(a/b for a,b in zip(ret,dd)),
             min_cagr_pct=min(ret),max_dd_pct=max(dd),min_net=min(numbers('net')))
    if 'ex5' in vals[0]:
        out['min_without5months']=min(numbers('ex5'))
    if control:
        checks=[]
        for r in vals:
            hurdle=num(r['delta'])>0 if group=='M21-scan' else num(r['cagr_pct'])>=12
            passed=hurdle and num(r['dd_pct'])<15 and num(r['ex5'])>0 and num(r['low_pp'])>0
            if str(passed)!=r['passed']:
                raise ValueError(('gate',model))
            checks.append(passed)
        out.update(passed=sum(checks),min_low_pp=min(numbers('low_pp')))
        if 'block_low' in vals[0]:
            out['min_block_pp']=min(numbers('block_low'))
    return out


def modern():
    panels={}
    for src,label,wide in [('m2151/scores.csv','model',False),
                           ('m21101/scores.csv','mode',True),('m21151/scores.csv','model',True)]:
        by_model=defaultdict(list)
        for r in read(src):
            by_model[r[label]].append(r)
        for name,rows in by_model.items():
            if name in panels:
                raise ValueError('duplicate label')
            panels[name]=(src,grid(rows,wide))
    for alias in ('mix','day1'):
        fields='net cagr_pct dd_pct ex5 mean_pp low_pp high_pp'.split()
        if alias=='day1':
            fields+=['block_low','block_high']
        reconcile(panels.pop(alias)[1],panels['base'][1],[(x,x) for x in fields])
    src='m21/scores.csv'
    scanner=grid(read(src))
    reconcile(scanner,panels['equal'][1],[('equal_net','net'),('equal_dd','dd_pct'),('equal_ex5','ex5')])
    for name,prefix in [('scanner40',''),('static40','static_')]:
        derived={}
        for k,r in scanner.items():
            net=num(r[prefix+'net'])
            derived[k]=dict(r if not prefix else {},net=net,dd_pct=r[prefix+'dd'],
                            cagr_pct=100*((1+net/1000)**(12/MONTHS[k[0]])-1))
        yield aggregate('M21-scan',name,'' if prefix else 'equal',src,derived)
    for name,(source,rows) in panels.items():
        if len(rows)==8:
            ref=next(iter(rows.values()))['control']
            group='M21-trend' if ref=='equal' else 'M21-core'
        else:
            ref='RE134'
            group='M21-yield' if name.endswith('_yield') else 'M21-mix'
        yield aggregate(group,name,'' if ref==name else ref,source,rows)


def history():
    prior=read('m21/historical.csv')
    for group,n,field in [('RE',51,'min_calmar'),('M20',24,'min_net')]:
        rows=[r for r in prior if r['group']==group]
        if len({r['model'] for r in rows})!=n or len(rows)!=n:
            raise ValueError('legacy count')
        for i,r in enumerate(sorted(rows,key=lambda x:(-num(x[field]),x['model'])),1):
            if int(r['rank'])!=i:
                raise ValueError('legacy ranking')
            yield r
    groups=defaultdict(list)
    for r in modern():
        groups[r['group']].append(r)
    for group,rows in groups.items():
        for i,r in enumerate(sorted(rows,key=lambda x:(-x.get('passed',-1),-x['min_calmar'],x['model'])),1):
            if r['control']:
                r['rank']=i
            yield {k:format(v,'.9f') if isinstance(v,float) else v for k,v in r.items()}


if __name__=='__main__':
    writer=csv.DictWriter(sys.stdout,FIELDS,lineterminator='\n')
    writer.writeheader()
    writer.writerows(history())
