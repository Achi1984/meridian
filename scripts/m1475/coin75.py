"""M14.71. Reconcile booked 7 bp OI-veto P&L with the pause baseline.

All terms are changes relative to baseline. relative_net is a separate
description of baseline fills flagged by the volume ratio. It is not a
fifth component of delta and does not model replacement entries.
"""
from collections import defaultdict
from datetime import datetime, timezone
from math import fsum, isclose, isfinite


def _summarize(key, rows):
    basket, coin, year = key
    base, veto, relative = [], [], []
    parts = dict(direct=[], indirect=[], added=[], resized=[])
    for r in rows:
        a, b = r['base'], r['veto']
        if a is not None:
            base.append(a)
            if r['relative']:
                relative.append(a)
        if b is not None:
            veto.append(b)
        if a is None:
            if b is not None:
                parts['added'].append(b)
        elif b is None:
            parts['direct' if r['blocked'] else 'indirect'].append(-a)
        else:
            parts['resized'].append(b-a)

    a, b = fsum(base), fsum(veto)
    delta = b-a
    totals = {k:fsum(v) for k,v in parts.items()}
    if not isclose(fsum(totals.values()), delta, abs_tol=1e-8, rel_tol=1e-12):
        raise ValueError('unreconciled OI contributions')
    return dict(basket=basket, coin=coin, year=year, signals=len(rows),
                base_n=len(base), veto_n=len(veto),
                base_net=round(a, 6), veto_net=round(b, 6), delta=round(delta, 6),
                **{k:round(v, 6) for k,v in totals.items()},
                direct_n=len(parts['direct']), indirect_n=len(parts['indirect']),
                added_n=len(parts['added']), shared_n=len(parts['resized']),
                relative_n=len(relative), relative_net=round(fsum(relative), 6))


def attribute(rows):
    """Use UTC entry years and a separate all-years row for each coin."""
    grouped = defaultdict(list)
    seen = set()
    for r in rows:
        key = r['basket'], r['coin']
        t = r['t']
        if not isinstance(t, int) or not 1672531200 <= t < 1796083200:
            raise ValueError('time outside study')
        if (key,t) in seen:
            raise ValueError('duplicate candidate')
        seen.add((key,t))
        if any(v is not None and not isfinite(v) for v in (r['base'],r['veto'])):
            raise ValueError('nonfinite fill')
        if r['blocked'] and r['veto'] is not None:
            raise ValueError('blocked signal traded in veto account')
        year = str(datetime.fromtimestamp(t, timezone.utc).year)
        for label in ('all', year):
            grouped[key + (label,)].append(r)
    return [_summarize(k, v) for k,v in sorted(grouped.items())]
