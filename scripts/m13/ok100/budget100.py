"""M13.98. Frozen historical orders. Shared limit applies only during collisions."""
from datetime import date
from decimal import Decimal
from pathlib import Path
import sys
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ok85'))
from replay85 import half, positive, size

LIMIT = Decimal('25')


def cap(f, raw):
    """Return accepted entry lot counts. Never force a cut to the older position.

    Process same-minute exits and partial covers before new entries. Apply the
    remaining budget proportionally to *rounded* proposed notionals. Dust freed
    by flooring or rejecting a subminimum order is not redistributed.
    """
    if f.duplicated(['venue','coin','day']).any():
        raise ValueError('duplicate order')
    result = {}
    for symbol, group in f.groupby('coin'):
        active = []
        for day, entries in group.groupby('day', sort=True):
            start = date.fromisoformat(day).toordinal()*1440
            active = [a for a in active if a[0]+a[1].minutes > start]
            used = Decimal(0)
            for opened, r, k, unit in active:
                n = result[k]
                if pd.notna(r.partial) and opened+r.partial <= start:
                    n -= half(n,r.step,raw[k][0][int(r.partial)])
                used += unit*n
            pending = []
            for r in entries.itertuples():
                k = r.venue,symbol,day
                if not 0 < r.minutes <= 7200 or r.lots != int(r.lots) or r.lots < 1:
                    raise ValueError(k)
                unit = positive(raw[k][0][0])*positive(r.step)
                pending.append((start,r,k,unit))
            requested = sum(unit*int(r.lots) for _,r,_,unit in pending)
            remaining = max(Decimal(0), LIMIT-used)
            constrained = (active or len(pending)>1) and requested>remaining
            added = Decimal(0)
            for order in pending:
                _,r,k,unit = order
                n = int(r.lots)
                if constrained:
                    share = remaining*unit*n/requested
                    n = min(n,size(share,r.step,raw[k][0][0])) if share else 0
                result[k] = n
                if n:
                    added += unit*n
                    active.append(order)
            if constrained and added > remaining:
                raise ValueError('shared budget exceeded')
    if len(result)!=len(f):
        raise ValueError('missing symbol or day')
    return result
