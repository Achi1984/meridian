"""M19.195 weekly realized ledger diagnostics. No capital reallocation."""
from math import fsum
from statistics import correlation
from history import guard
from weeks import weekly


def stats(base,short):
    """Union of UTC ISO exit weeks. Missing leg in an active week earns zero.

    both_loss counts concurrent losses, joint_loss counts negative sums.
    covered counts positive short contributions, even partial offsets.
    Empty CSV cells mean undefined: correlation needs two observations and
    variation in both legs, and the worst week requires at least one exit.
    An empty sum of contributions is zero. Ties use earliest ISO week.
    """
    guard()
    b,s = weekly(base),weekly(short)
    keys = sorted(b.keys() | s.keys())
    x = [b.get(w,0.) for w in keys]
    y = [s.get(w,0.) for w in keys]
    joint = [a+c for a,c in zip(x,y)]
    worst = min(range(len(keys)),key=joint.__getitem__,default=None)
    return dict(active_weeks=len(keys),
                corr=correlation(x,y) if len(set(x))>1 and len(set(y))>1 else None,
                base_loss=sum(a<0 for a in x),
                short_loss=sum(c<0 for c in y),
                both_loss=sum(a<0 and c<0 for a,c in zip(x,y)),
                joint_loss=sum(v<0 for v in joint),
                covered=sum(a<0<c for a,c in zip(x,y)),
                fully_offset=sum(a<0 and v>=0 for a,v in zip(x,joint)),
                short_on_base_loss=fsum(c for a,c in zip(x,y) if a<0),
                worst_joint=joint[worst] if worst is not None else None,
                worst_week='%04d-W%02d'%keys[worst] if worst is not None else None)
