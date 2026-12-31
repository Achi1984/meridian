"""Minute coverage and continuous replay, never substitute missing data."""
import math
from collections import Counter
from observe import MIN, KEYS, assess, book, price
from pair import FIRST, WEEK, Pair, SEED, asset, finite, CAP


def select(rows):
    chosen={}
    duplicates=0
    for r in rows:
        t=r['ms']
        if (type(t)!=int or t%MIN or type(r['start'])!=int or
                not t<=r['start']<t+MIN or r['schema']!=1 or not r['source']):
            raise ValueError('bad envelope')
        if t in chosen:
            duplicates+=1
            prev=chosen[t]
            if (prev['start'],prev['source'])<=(r['start'],r['source']):
                if (prev['start'],prev['source'])==(r['start'],r['source']) and prev!=r:
                    raise ValueError('conflicting duplicate')
                continue
        chosen[t]=r
    return chosen,duplicates


def check(r):
    obs=r['obs']
    t=r['ms']
    gaps=assess(t,obs)
    for k in KEYS:
        v=obs.get(k,{})
        if 'asof' not in v:
            continue
        try:
            if any(type(v[a])!=int for a in ('asof','request','received')) or v['request']<r['start']:
                raise ValueError('clock')
            if k.endswith(':book'):
                calc=book({a:v[a]['levels'] for a in ('asks','bids')},asset(k.split(':')[0]))
                if any(v[a]!=val for a,val in calc.items()):
                    raise ValueError('book mismatch')
            elif k.endswith(':mark'):
                price(v['mark'])
            else:
                p=v['position']
                if type(v['closed'])!=int or v['closed']<0 or not finite(v['net']):
                    raise ValueError('ledger')
                if p is not None and (type(p['start'])!=int or not 0<p['start']<=v['asof']
                        or type(p['side'])!=int or p['side'] not in (-1,1)
                        or not math.isclose(price(p['entry'])*price(p['qty']),SEED[k][0],abs_tol=.001)):
                    raise ValueError('position')
        except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
            gaps.append(k+':invalid')
    if r['quality'] is not True and not gaps:
        gaps.append('rejected')
    return gaps


def minute(r):
    obs=r['obs']
    arms={k:dict(obs[k],mark=obs[asset(k)+':mark']['mark']) for k in SEED}
    return dict(ms=r['ms'],source=r['source'],quality=True,arms=arms,
                exchange_ms=max(v['asof'] for k,v in obs.items() if k not in SEED),
                received_ms=max(v['received'] for v in obs.values()))


def exposure(m):
    gross=pnl=0.
    for v in m['arms'].values():
        p=v['position']
        if p:
            gross+=p['qty']*v['mark']
            pnl+=p['side']*p['qty']*(v['mark']-p['entry'])
    return dict(ms=m['ms'],paper_gross=gross,paper_mark_pnl=pnl,
                margin_free=None,liquidation_distance=None)


def advance(history,m):
    for k,(_,count,net,_) in SEED.items():
        v=m['arms'][k]
        delta=v['net']-(net+math.fsum(history[k]))
        n=v['closed']-count-len(history[k])
        if n==1:
            history[k].append(delta)
        elif n or abs(delta)>1e-9:
            raise ValueError('unverified seed')


def report(rows,until):
    """Exclusive as-of. A broken continuous path cannot restart at a week boundary."""
    if type(until)!=int or until%MIN:
        raise ValueError('cutoff')
    chosen,dups=select(r for r in rows if r['ms']<until)
    gaps=Counter()
    valid=set()
    latest=None
    history={k:[] for k in SEED}
    failure=None
    for t,r in sorted(chosen.items()):
        errors=check(r)
        gaps.update(errors)
        if errors:
            continue
        valid.add(t)
        m=minute(r)
        latest=exposure(m)
        if t<FIRST and not failure:
            try:
                advance(history,m)
            except ValueError as exc:
                failure=[t,str(exc)]
    pair=Pair(history)
    weeks=[]
    for start in range(FIRST,until,WEEK):
        end=min(until,start+WEEK)
        w=dict(start=start,elapsed=(end-start)//MIN,missing=0,usable=0,paired=0,result=None)
        stats={k:dict(peak=pair.equity[k],drawdown=0.,max_used=0.,min_open_pnl=0.,locks=0)
               for k in ('U','G')}
        for t in range(start,end,MIN):
            w['missing']+=int(t not in chosen)
            w['usable']+=int(t in valid)
            if failure:
                continue
            if t not in valid:
                failure=[t,'missing' if t not in chosen else 'invalid']
                continue
            try:
                out=pair.step(minute(chosen[t]))
            except ValueError as exc:
                failure=[t,str(exc)]
                continue
            w['paired']+=1
            for k,s in stats.items():
                a=out[k]['arms'].values()
                s['peak']=max(s['peak'],pair.equity[k])
                s['drawdown']=max(s['drawdown'],s['peak']-pair.equity[k])
                s['max_used']=max(s['max_used'],math.fsum(p['nominal'] for p in a)/CAP)
                s['min_open_pnl']=min(s['min_open_pnl'],math.fsum(p['mark_pnl'] for p in a))
                s['locks']+=int(pair.locked[k])
        if w['paired']==10080:
            for k,s in stats.items():
                s['change']=pair.equity[k]-pair.opening[k]
            w['result']=stats
        weeks.append(w)
    return dict(until=until,minutes=len(chosen),duplicates=dups,valid=len(valid),
                causes=dict(gaps),last_valid_paper=latest,first_failure=failure,weeks=weeks)
