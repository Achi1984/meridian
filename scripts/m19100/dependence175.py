"""M19.174. Weekly co-movement of independent realized USDT ledgers.

Windows are [start, stop) by UTC exit. Include partial boundary weeks.
All-calendar correlations zero-fill inactive weeks. Joint correlations
require at least one exit on both sides, even if a weekly sum is zero.
The best five weeks come from active weeks only, earlier first on ties.
"""
from itertools import combinations
from math import fsum
from statistics import correlation

from history import guard
from weeks import weekly, top5

DAY = 86400000
WEEK = 7*DAY
MONDAY = 4*DAY
KEYS = ('algo','long','short')


def _corr(pairs):
    if len(pairs)<2:
        return None
    x,y = zip(*pairs)
    if min(x)==max(x) or min(y)==max(y):
        return None
    return correlation(x,y)


def compare(streams,start,stop):
    if type(start) is not int or type(stop) is not int or not 0<=start<stop:
        raise ValueError('window')
    guard(stop-1)
    if set(streams)!=set(KEYS):
        raise ValueError('three ledgers required')
    monday = start-(start-MONDAY)%WEEK
    calendar = weekly((max(start,t),0.) for t in range(monday,stop,WEEK))
    data = {}
    counts = {}
    for key in KEYS:
        rows = list(streams[key])
        weekly(rows)  # Reject bad values and timestamps even outside the window.
        filtered = [(t,p) for t,p in rows if start<=t<stop]
        counts[key] = len(filtered)
        data[key] = weekly(filtered)
    result = []
    for a,b in combinations(KEYS,2):
        x,y = data[a],data[b]
        joint = sorted(x.keys() & y.keys())
        pairs = [(x.get(k,0.),y.get(k,0.)) for k in calendar]
        losses = {k for k in x if x[k]<0}
        losses_b = {k for k in y if y[k]<0}
        shared = sorted(losses & losses_b)
        best_a,best_b = set(top5(x)),set(top5(y))
        result.append(dict(
            a=a,b=b,n=len(calendar),trades_a=counts[a],trades_b=counts[b],
            active_a=len(x),active_b=len(y),joint=len(joint),
            corr_all=_corr(pairs),corr_joint=_corr([(x[k],y[k]) for k in joint]),
            net_a=fsum(x.values()),net_b=fsum(y.values()),
            loss_weeks_a=len(losses),loss_weeks_b=len(losses_b),
            both_loss=len(shared),a_both_loss_net=fsum(x[k] for k in shared),
            b_both_loss_net=fsum(y[k] for k in shared),
            b_active_on_a_loss=len(losses & y.keys()),
            b_wins_on_a_loss=sum(y.get(k,0)>0 for k in losses),
            b_net_on_a_loss=fsum(y.get(k,0.) for k in losses),
            a_wins_on_b_loss=sum(x.get(k,0)>0 for k in losses_b),
            a_net_on_b_loss=fsum(x.get(k,0.) for k in losses_b),
            overlap_top5=len(best_a & best_b) if min(len(x),len(y))>=5 else None,
            b_ex_a5=fsum(v for k,v in y.items() if k not in best_a) if len(x)>=5 else None,
            a_ex_b5=fsum(v for k,v in x.items() if k not in best_b) if len(y)>=5 else None))
    return result
