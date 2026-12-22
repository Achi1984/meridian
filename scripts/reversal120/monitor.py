"""V12.66. Pure validator for the two Northflank samples. No service access."""
from ast import literal_eval

EXPECTED={'V2':None,'V3':.50,'V4':.30,'V5':.75}


def sample(line):
    tag,now,start,at,reported,mode,missing,arms=line.strip().split(maxsplit=7)
    now,start,at,reported,missing=map(int,(now,start,at,reported,missing))
    if (tag!='V266' or mode!='paper' or start!=1797800167 or missing<0
            or not start<=at<=reported<=now or now-at>=180):
        raise ValueError('wrong run or stale snapshot')
    rows=literal_eval(arms)
    if rows!=[(k,k,1000,t,at) for k,t in EXPECTED.items()]:
        raise ValueError('missing or inconsistent arm')
    return now,at,missing


def check(first,second):
    n,a,m=sample(first)
    now,at,missing=sample(second)
    if now-n<35 or at<=a or missing<m:
        raise ValueError('progress not verified')
    return dict(asof=at,advanced=at-a,missing=missing,new_gaps=missing-m)
