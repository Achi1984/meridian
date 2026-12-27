"""One currency, one accounting period. Require evidence even for zero."""
from fractions import Fraction as F

CATEGORIES=('hosting','actions','storage','ai','data','work')
def allocate(lines):
    ids=set()
    seen=set()
    totals={k:F(0) for k in ('ALGO240','WLD','other')}
    for ident,kind,amount,shares in lines:
        if (not ident or ident in ids or kind not in CATEGORIES or
            type(amount) is not int or amount<0 or set(shares)!=set(totals)
            or any(type(v) is not int or v<0 for v in shares.values())
            or sum(shares.values())!=10000):
            raise ValueError('unverified cost allocation')
        ids.add(ident)
        seen.add(kind)
        for k,bp in shares.items():
            totals[k]+=F(amount*bp,10000)
    missing=sorted(set(CATEGORIES)-seen)
    return dict(missing=missing,confirmed_cents=totals if not missing else None)
