"""Frozen QF61 model intervals and QF71 observed minute paths are separate."""
from collections import defaultdict
from itertools import groupby
import math
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'qf71'))
from pair import ARMS, CAP, FIRST, MINUTE, SEED, Pair, allocate, finite, update


def _validate(t):
    if (t['arm'] not in ARMS or type(t['start'])!=int or t['start']<=0
            or not finite(t['side']) or t['side'] not in (-1,1)
            or not finite(t['entry']) or not finite(t['qty']) or min(t['entry'],t['qty'])<=0
            or not math.isclose(t['entry']*t['qty'],SEED[t['arm']][0],abs_tol=.001)):
        raise ValueError('bad entry or changed original nominal')
    receipt=t.get('entry_known')
    if receipt is not None and (type(receipt)!=int or receipt<t['start']):
        raise ValueError('entry receipt')
    if t['end'] is None:
        return
    if (type(t['end'])!=int or type(t['known'])!=int or not t['start']<t['end']<=t['known']
            or receipt is not None and receipt>t['known']
            or not all(finite(t[k]) for k in ('net','funding','fees','slippage'))
            or min(t['fees'],t['slippage'])<0):
        raise ValueError('bad exit or costs')


def replay(trades, opens=None):
    """Use model ends for reservation releases, receipt times for EWMA and closed DD.

    WLD end is the end of the exit candle. Inputs are validated by ledger.py.
    No mark path is inferred from this replay. Intratrade locks are unknown.
    """
    rows=list(trades)
    if any(t['end'] is None for t in rows):
        raise ValueError('open position among exits')
    for arm,p in (opens or {}).items():
        if arm not in ARMS:
            raise ValueError('unknown arm')
        if p is not None:
            if p.get('arm',arm)!=arm or p.get('end') is not None:
                raise ValueError('invalid open')
            rows.append(dict(p,arm=arm,end=None))
    for t in rows:
        _validate(t)
    rows.sort(key=lambda t:(t['start'],t['arm']))
    exits=sorted((t for t in rows if t['end'] is not None),key=lambda t:(t['known'],t['end']))
    variance={a:.01**2 for a in ARMS}
    modes=('U','G')
    held={k:{} for k in modes}
    cash={k:defaultdict(list) for k in modes}
    results={k:dict(allocated=0,peak=0.,sum_entries=0.,extra_algo_denied=0,
                    stress_cost=0.,worst_open=None,lock_minutes=None) for k in modes}
    records=[]
    until={}
    cursor=0
    for now,batch in groupby(rows,key=lambda t:t['start']):
        # Never size a leg with an exit first received in this same instant.
        while cursor<len(exits) and exits[cursor]['known']<now:
            e=exits[cursor]
            arm=e['arm']
            variance[arm]=update(variance[arm],e['net'],arm)
            cursor+=1
        until={a:end for a,end in until.items() if end is None or end>now}
        group=list(batch)
        req={}
        for t in group:
            arm=t['arm']
            if arm in until or arm in req:
                raise ValueError('duplicate or overlapping arm')
            req[arm]=SEED[arm][0]*min(1.,.01/math.sqrt(variance[arm]))
        sizes={}
        for k,r in results.items():
            held[k]={a:n for a,n in held[k].items() if a in until}
            sizes[k]=allocate(req,held[k],k=='G')
            held[k].update(sizes[k])
            used=math.fsum(held[k].values())
            if used>CAP+1e-8:
                raise ValueError('over budget')
            r['peak']=max(r['peak'],used)
        for t in group:
            a=t['arm']
            until[a]=t['end']
            amounts={k:sizes[k].get(a,0.) for k in modes}
            if a.startswith('ALGO') and amounts['U']>0 and not amounts['G']:
                results['G']['extra_algo_denied']+=1
            records.append(dict(arm=a,start=now,end=t['end'],request=req[a],**amounts))
            for k,r in results.items():
                n=amounts[k]
                r['allocated']+=int(n>0)
                r['sum_entries']+=n
                if t['end'] is not None:
                    scale=n/SEED[a][0]
                    cash[k][t['known']].append(t['net']*scale)
                    r['stress_cost']+=scale*(t['fees']+t['slippage']+max(0.,t['funding']))
    for k,r in results.items():
        level=high=dd=0.
        for _,legs in sorted(cash[k].items()):
            level+=math.fsum(legs)
            high=max(high,level)
            dd=max(dd,high-level)
        by_arm=None if opens is None else {a:held[k].get(a,0.) if a in until and until[a] is None
                                          else 0. for a in ARMS}
        current=None if by_arm is None else math.fsum(by_arm.values())
        r.update(net=level,stress_net=level-r['stress_cost'],close_dd=dd,
                 peak_stress_used=r['peak']*.055,current=current,current_by_arm=by_arm,
                 remaining=None if current is None else max(0.,10-current*.055))
    return dict(kind='model_intervals_only',initial_each=1000.,nominal_cap=CAP,
                loss_limit=10.,closed=len(exits),allocations=records,
                net_delta=results['G']['net']-results['U']['net'],**results)


def paired(rows, history=None):
    """Validated QF71 minute() input only. Broken series never restart.

    Report continuous observed prefix, never a weekly return. Missing marks
    invalidate the comparison instead of creating a zero or resetting locks.
    """
    pair=Pair(history)
    stats={k:dict(peak=1000.,drawdown=0.,worst_open=0.,lock_minutes=0,
                  max_nominal=0.) for k in ('U','G')}
    count=0
    for row in rows:
        if (row['ms']!=FIRST+count*MINUTE or row.get('kind')=='provisional_model'
                or row.get('eligible_for_qf71') is False):
            raise ValueError('not a continuous QF71 path')
        sample=pair.step(row)
        for k,s in stats.items():
            s['peak']=max(s['peak'],pair.equity[k])
            s['drawdown']=max(s['drawdown'],s['peak']-pair.equity[k])
            s['worst_open']=min(s['worst_open'],pair.equity[k]-sample[k]['balance'])
            s['lock_minutes']+=int(pair.locked[k])
            s['max_nominal']=max(s['max_nominal'],math.fsum(pair.held[k].values()))
        count+=1
    return dict(minutes=count,observed=stats if count else None)
