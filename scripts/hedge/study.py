"""Offline cross-margin simulation using frozen #2307 windows."""
import csv
import hashlib
import json
from pathlib import Path
from statistics import stdev
import sys


def inputs(path):
    assert hashlib.sha256(path.read_bytes()).hexdigest()=='82e8abbcca1ae3ac7b9b1318d16464e31292b7b39eade465bb700a90ca6853ab'
    with path.open() as f:
        windows = {(day,c):w for day,c,*w in map(json.loads,f)}
    with open('signals.csv') as f:
        for r in csv.DictReader(f):
            day = r['day']
            assert '2021-12-01'<=day<'2026-12-01'
            r['distance'] = max(.02,2*stdev(float(r['d'+str(i)]) for i in range(8,1,-1)))
            r['legs'] = [windows[day,c] for c in (r['weak'],'ETHUSDT')]
            check = trade(r,1000,168,'fixed',.001)
            assert abs(check['net']-float(r['net']))<1e-6
            yield r


def trade(r,size,horizon,mode,fee):
    a,b = r['legs']
    end = min(int(r['hours']),horizon)
    reason = 'time' if end==horizon else 'archive'
    rates = [{k:v for k,_,v in w[2]} for w in (a,b)]
    paid = 0
    trace = [-2*fee]
    pending = None
    for h in range(1,end+1):
        m,n = a[1][h],b[1][h]
        x,y = m/a[0][0],n/b[0][0]
        paid += (rates[1].get(h,0)*y-rates[0].get(h,0)*x)/2
        gross,exposure = (y-x)/2,(x+y)/2
        marked = gross-paid-fee*(1+exposure)
        trace.append(marked)
        if pending or h==end:
            if a[0][h] and b[0][h]:
                x,y = a[0][h]/a[0][0],b[0][h]/b[0][0]
                net = (y-x)/2-paid-fee*(1+(x+y)/2)
                trace.append(net)
                return dict(net=size*net,reason=pending or reason,h=h,trace=trace)
            continue
        if mode in ('stop','warn') and gross<=-r['distance']:
            pending = 'stop'
        elif mode=='warn':
            da,db = m/a[1][h-1]-1,n/b[1][h-1]-1
            if da>=.05 and da-db>=.03:
                pending = 'warning'
    raise ValueError(r['day'])


def account(rows,horizon,mode,fee,omit=()):
    cash = peak = 1000.
    dd = 0.
    log = []
    for r in rows:
        if r['day'] in omit:
            continue
        size = min(1000,.9*cash)
        if mode!='fixed':
            size = min(size,.01*cash/r['distance'])
        result = trade(r,size,horizon,mode,fee)
        a,b = r['legs']
        for k,ret in enumerate(result['trace']):
            value = cash+size*ret
            if 0<k<=result['h']:
                exposure = size*(a[1][k]/a[0][0]+b[1][k]/b[0][0])/2
                if value<=.05*exposure:
                    value -= .01*exposure
                    result.update(reason='liquidation',h=k)
            peak = max(peak,value)
            dd = max(dd,1-value/peak)
            if result['reason']=='liquidation':
                break
        log.append(dict(day=r['day'],symbol=r['weak'],size=size,h=result['h'],
                        exit=result['reason'],net=value-cash,balance=value))
        cash = value
        if result['reason']=='liquidation' or cash<=0:
            break
    return dict(n=len(log),net=cash-1000,dd=100*dd,
                **{k:sum(t['exit']==k for t in log) for k in ('stop','warning','liquidation')}),log


def write(name,rows):
    with open(name+'.csv','w') as f:
        out = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        for row in rows:
            out.writerow({k:round(v,8) if isinstance(v,float) else v for k,v in row.items()})


def run(path):
    rows = list(inputs(path))
    summary,ledger = [],[]
    cases = [(168,'fixed')]+[(h,m) for h in (12,24,48,72) for m in ('fixed','dynamic','stop','warn')]
    for group in ('filtered','all'):
        for block in ('early','late'):
            sub = [r for r in rows if r['block']==block and (group=='all' or r['selected']=='True')]
            assert len(sub)=={'filtered':{'early':11,'late':12},'all':{'early':75,'late':59}}[group][block]
            for h,mode in cases:
                row = dict(group=group,block=block,hours=h,mode=mode)
                for mult in (1,2):
                    full,log = account(sub,h,mode,.001*mult)
                    omit = [t['day'] for t in sorted(log,key=lambda t:-t['net'])[:5]]
                    trimmed,log2 = account(sub,h,mode,.001*mult,omit)
                    for trim,trades in [(0,log),(5,log2)]:
                        ledger.extend(dict(group=group,block=block,hours=h,mode=mode,cost=mult,trim=trim,**t) for t in trades)
                    if mult==1:
                        row.update(full,ex5=trimmed['net'])
                    else:
                        row.update(double=full['net'],double_dd=full['dd'],combined=trimmed['net'])
                    row['any_liq']=bool(row.get('any_liq') or full['liquidation'] or trimmed['liquidation'])
                if h==168:
                    ref = row['dd']
                row['pass_block']=row['n']>=30 and min(row['net'],row['combined'])>0 and not row['any_liq'] and row['dd']<=ref
                summary.append(row)
    write('results',summary)
    write('ledger',ledger)


if __name__=='__main__':
    run(Path(sys.argv[1]))
