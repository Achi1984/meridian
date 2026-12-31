"""Non-trading overlay on frozen QF91 G requests. No resubmission."""
from itertools import groupby
import math
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'qf91'))
import budget
from pair import ARMS, CAP, asset, finite
from events import outstanding, receipt_peak


def unique(trades,opens):
    records={}
    repeats=0
    for t in [*trades,*opens.values()]:
        key=t['arm'],t['start']
        if key in records:
            if records[key]!=t:
                raise ValueError('conflicting position identity')
            repeats+=1
            continue
        if t['arm'] not in ARMS or type(t['start'])!=int or t['start']<=0:
            raise ValueError('position identity')
        if t['side'] not in (-1,1) or (t['arm']!='WLD' and t['side']!=1):
            raise ValueError('position direction')
        if t.get('end') is not None:
            if type(t.get('exit_known'))!=int or t['exit_known']!=t['known'] or t['exit_known']<t['end']:
                raise ValueError('missing or inconsistent confirmation')
        elif t.get('exit_known') is not None:
            raise ValueError('unexpected release')
        records[key]=t
    if any(v['arm']!=k or v.get('end') is not None for k,v in opens.items()):
        raise ValueError('open identity')
    return records,repeats


def guard(requests):
    """One locked asset per start batch. Missing exits never release capital."""
    active={}
    seen=set()
    decisions=[]
    peak=0.
    for now,batch in groupby(sorted(requests,key=lambda r:(r['start'],r['arm'])),key=lambda r:r['start']):
        active={k:v for k,v in active.items() if v['until'] is None or v['until']>=now}
        occupied={asset(a) for a,_ in active}
        used=math.fsum(v['reserved'] for v in active.values())
        group=list(batch)
        accepted=[]
        for r in group:
            a,n,until=r['arm'],r['G'],r['until']
            if (a not in ARMS or type(now)!=int or now<=0 or (a,now) in seen or
                    not finite(n) or not 0<=n<=CAP+1e-8 or
                    until is not None and (type(until)!=int or until<now)):
                raise ValueError('invalid reservation')
            seen.add((a,now))
            if n>0 and asset(a) not in occupied:
                accepted.append(n)
        total=math.fsum(accepted)
        free=max(0.,CAP-used)
        ratio=min(1.,free/total) if total and free>1e-8 else 0.
        for r in group:
            a,n=r['arm'],r['G']
            symbol=asset(a)
            if n==0:
                status='baseline_zero'
            elif symbol in occupied:
                status='pending_same_asset'
            elif not ratio:
                status='budget_full'
            else:
                status='reduced' if ratio<1-1e-12 else 'reserved'
            size=n*ratio if status in ('reduced','reserved') else 0.
            d=dict(r,reserved=size,status=status,lot=f'{symbol}-{now}' if size else None)
            decisions.append(d)
            if size:
                active[a,now]=d
        gross=math.fsum(d['reserved'] for d in active.values())
        if gross>CAP+1e-8 or len({v['lot'] for v in active.values()})>len({asset(a) for a,_ in active}):
            raise ValueError('unsafe occupancy')
        peak=max(peak,gross)
    return decisions,peak


def compare(trades,opens):
    book,repeats=unique(trades,opens)
    closed=[t for t in book.values() if t.get('end') is not None]
    if len(closed)+len(opens)!=len(book):
        raise ValueError('unknown position state')
    model=budget.replay(closed,opens)
    requests=[]
    for a in model['allocations']:
        t=book[a['arm'],a['start']]
        requests.append(dict(arm=a['arm'],start=a['start'],G=a['G'],until=t.get('exit_known')))
    decisions,peak=guard(requests)
    held=math.fsum(d['reserved'] for d in decisions if d['until'] is None)
    return dict(duplicates=repeats,closed=len(closed),decisions=decisions,
                model_peak=model['G']['peak_stress_used'],
                visibility=receipt_peak(closed,opens,model),
                delayed=outstanding(closed,opens,model)['G'],
                guarded_peak=peak*.055,open_nominal=held,open_stress=held*.055,
                remaining=max(0.,10-held*.055),loss_lock_observed=None)
