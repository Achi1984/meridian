"""Reconcile earlier model positions with later, separately timed publications."""
from collections import Counter
import json
import math
import sys
from shadow import MIN, ARMS, STEP


def same(a,b):
    if a is None or b is None:
        return a is b
    return (a['start']==b['start'] and a['side']==b['side'] and
            all(math.isclose(a[k],b[k],rel_tol=1e-10) for k in ('entry','qty')))


def summarize(rows,begin,end):
    if begin%MIN or end%MIN or begin>=end:
        raise ValueError('bad window')
    chosen={}
    duplicates=0
    for r in rows:
        t=r['ms']
        if (type(t)!=int or t%MIN or not t<=r['start']<t+MIN
                or r['kind']!='provisional_model' or r['eligible_for_qf71'] is not False
                or not r['source'] or set(r['arms'])!=set(ARMS)):
            raise ValueError('bad envelope')
        if not begin<=t<end:
            continue
        if t in chosen:
            duplicates+=1
            prev=chosen[t]
            key=lambda row:(row['start'],row['source'])
            if key(prev)==key(r) and prev!=r:
                raise ValueError('conflicting duplicate')
            if key(prev)<=key(r):
                continue
        chosen[t]=r
    causes=Counter()
    pending={}
    checks=[]
    complete=0
    last=None
    stale=Counter()
    gaps=[]
    for t in range(begin,end,MIN):
        if t not in chosen:
            gaps.append(t)
            continue
        row=chosen[t]
        gross=move=0.
        good=True
        for arm,a in row['arms'].items():
            if 'gap' in a:
                causes[arm+':'+a['gap']]+=1
                good=False
                continue
            step=STEP[arm.split('-')[0]]
            b=a['boundary']
            if (not t<=a['mark_ms']<=a['received']<t+MIN or b%step or b>t
                    or a['through']!=t//step*step+step or a['paper_age_ms']<0):
                raise ValueError('clock')
            if a['paper_age_ms']>5*MIN:
                stale[arm]+=1
            # One prospective snapshot at the last minute before each close.
            # Compare only when that exact completed boundary is published.
            if (arm,b) in pending:
                old=pending.pop((arm,b))
                match=(same(old['position'],a['paper']['position'])
                       and old['closed']==a['paper']['closed'])
                checks.append(dict(arm=arm,boundary=b,model_ms=old['received'],
                                   publication_seen=a['received'],match=match))
            if t+MIN==a['through']:
                pending[arm,t+MIN]=dict(position=a['position'],received=a['received'],
                    closed=a['paper']['closed']+sum(x['action']=='exit' for x in a['events']))
            gross+=a['gross']
            move+=a['open_move']
        if good:
            complete+=1
            last=dict(ms=t,gross=gross,open_move_before_costs=move)
    return dict(begin=begin,end=end,expected=(end-begin)//MIN,observed=len(chosen),
                duplicates=duplicates,missing=gaps,model_minutes=complete,
                errors=dict(causes),stale_paper=dict(stale),last_model=last,
                checks=checks,pending=[dict(arm=k,boundary=t) for k,t in pending],
                qf71_admitted=0,weekly_return=None)


if __name__=='__main__':
    with open(sys.argv[1]) as f:
        rows=list(map(json.loads,f))
    print(json.dumps(summarize(rows,rows[0]['ms'],rows[-1]['ms']+MIN),allow_nan=False))
