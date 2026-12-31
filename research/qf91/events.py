"""Event identity and first observation, never fills or counterfactual receipts."""
from collections import Counter
from statistics import median

MIN=60000
ARMS=('ALGO-120','ALGO-240','WLD')


def journal(trades,opens):
    legs={}
    for trade in list(trades)+list(opens.values()):
        arm=trade['arm']
        steps=[('entry',trade['start'],trade['entry_known'])]
        if 'end' in trade:
            steps.append(('exit',trade['exit_bar_ms'] if arm=='WLD' else trade['end'],trade['exit_known']))
        for action,t,known in steps:
            key=(arm,action,t,trade['side'])
            if (arm not in ARMS or type(t)!=int or type(trade['side'])!=int or trade['side'] not in (-1,1)
                    or t%(MIN*(30 if arm=='WLD' else 15)) or key in legs
                    or known is not None and (type(known)!=int or known<t)):
                raise ValueError('invalid journal key or clock')
            legs[key]=known
    return legs


def latency(legs):
    result={}
    for arm in ARMS:
        result[arm]={}
        for action in ('entry','exit'):
            values=[(t,k) for (a,x,t,_),k in legs.items() if (a,x)==(arm,action)]
            # WLD has only bar-level exit precision. Measure from confirmation.
            delays=[(k-t)/MIN-(30 if arm=='WLD' and action=='exit' else 0)
                    for t,k in values if k is not None]
            if any(d<0 for d in delays):
                raise ValueError('impossible receipt')
            result[arm][action]=dict(legs=len(values),timed=len(delays),
                median_minutes=median(delays) if delays else None,max_minutes=max(delays,default=None))
    return result


def choose(rows,begin,end):
    selected={}
    duplicates=0
    for r in rows:
        t=r['ms']
        if (type(t)!=int or t%MIN or type(r['start'])!=int or not t<=r['start']<t+MIN
                or r['kind']!='provisional_model' or r['eligible_for_qf71'] is not False
                or not r['source'] or set(r['arms'])!=set(ARMS)):
            raise ValueError('bad shadow envelope')
        if not begin<=t<end:
            continue
        if t in selected:
            duplicates+=1
            prev=selected[t]
            key=lambda row:(row['start'],row['source'])
            if key(prev)==key(r) and prev!=r:
                raise ValueError('conflicting samples')
            if key(prev)<=key(r):
                continue
        selected[t]=r
    return selected,duplicates


def reconcile(legs,rows,begin,end):
    """Window by model bar. A later receipt can confirm a key, never an exit price."""
    if begin>=end or begin%MIN or end%MIN:
        raise ValueError('window')
    selected,duplicates=choose(rows,begin,end)
    first={}
    repeats=0
    gaps=Counter()
    for t,r in sorted(selected.items()):
        for arm,v in r['arms'].items():
            if 'gap' in v:
                gaps[arm]+=1
                continue
            rx=v['received']
            if type(rx)!=int or not r['start']<=rx<t+MIN or not t<=v['mark_ms']<=rx:
                raise ValueError('bad receipt')
            step=(30 if arm=='WLD' else 15)*MIN
            seen=set()
            for event in v['events']:
                at,side,action=event['at'],event['side'],event['action']
                if (type(at)!=int or at%step or not v['boundary']<=at<=t
                        or type(side)!=int or side not in (-1,1) or action not in ('entry','exit')):
                    raise ValueError('bad event')
                key=arm,action,at,side
                if (key in seen or arm!='WLD' and side!=1
                        or event['provisional'] is not (at==t//step*step)):
                    raise ValueError('ambiguous model event')
                seen.add(key)
                if at<begin:
                    continue
                if key in first:
                    repeats+=1
                else:
                    first[key]=(rx,event['provisional'])
    details=[]
    keys={k for k in legs if begin<=k[2]<end}|set(first)
    for k in sorted(keys,key=lambda x:(x[2],x[0],x[1],x[3])):
        rx,provisional=first.get(k,(None,None))
        known=legs.get(k)
        if k not in legs:
            status='unconfirmed'
        elif rx is None:
            status='journal_only'
        elif known is None:
            status='unknown_clock'
        elif rx<(known if k[0]=='WLD' else known//1000*1000):
            status='observed_before_receipt'
        else:
            status='late_or_equal'
        details.append(dict(arm=k[0],action=k[1],bar=k[2],position_side=k[3],model_seen=rx,
                            journal_seen=known,status=status,provisional=provisional))
    return dict(begin=begin,end=end,expected=(end-begin)//MIN,observed=len(selected),
                missing=(end-begin)//MIN-len(selected),duplicates=duplicates,
                repeat_events=repeats,arm_gaps=dict(gaps),events=details,
                counts=dict(Counter(d['status'] for d in details)),exchange_fills=None)


def outstanding(trades,opens,model):
    """Keep the original allocations. Stress their release time only.

    At each historical model start count earlier slices through the time at
    which their exit became knowable. This is uncertainty, not a second PnL.
    """
    from itertools import groupby
    from math import fsum
    book={(x['arm'],x['start']):x for x in trades+list(opens.values())}
    result={}
    for mode in ('U','G'):
        active=[]
        peak=0.
        over=[]
        delayed=0
        for now,batch in groupby(sorted(model['allocations'],key=lambda x:x['start']),key=lambda x:x['start']):
            active=[(x,n) for x,n in active if x.get('known') is None or x['known']>=now]
            new=[(book[r['arm'],now],r[mode]) for r in batch if r[mode]>0]
            if not new:
                continue
            unreleased=fsum(n for x,n in active if x.get('end') is not None and x['end']<=now)
            delayed+=int(unreleased>0)
            active.extend(new)
            nominal=fsum(n for x,n in active)
            peak=max(peak,nominal)
            if nominal>model['nominal_cap']+1e-8:
                over.append(dict(start=now,nominal=nominal,unconfirmed=unreleased,
                                 stress=nominal*.055,arms=[x['arm'] for x,n in active]))
        result[mode]=dict(peak_nominal=peak,peak_stress=peak*.055,
                          delayed_batches=delayed,above_limit=over)
    return result


def receipt_peak(trades,opens,model):
    """Report-time visibility of unchanged slices. Same-receipt round trips have no span."""
    from math import fsum
    book={(x['arm'],x['start']):x for x in trades+list(opens.values())}
    spans=[]
    for a in model['allocations']:
        x=book[a['arm'],a['start']]
        if x.get('entry_known') is None:
            return None
        spans.append((x['entry_known'],x.get('exit_known'),a))
    result={}
    for mode in ('U','G'):
        peak=max((fsum(a[mode] for start,end,a in spans if start<=t and (end is None or t<end))
                  for t,_,_ in spans),default=0.)
        result[mode]=dict(peak_nominal=peak,peak_stress=peak*.055)
    return result
