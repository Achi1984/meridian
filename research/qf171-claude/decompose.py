"""QF178-180: net early result E against net late result L, split into profit and loss parts.

Signs: E and L are net results (profit positive). Missing or non-finite values
give None in every field, never a silent zero.

Identity: E - L = (gain_reduction - missed_profit) + (avoided_loss - loss_reduction)
"""
from decimal import Decimal
from math import isfinite

FIELDS = ('missed_profit', 'gain_reduction', 'avoided_loss', 'loss_reduction',
          'early_minus_late', 'late_minus_early')


def _num(x):
    if x is None or isinstance(x, bool):
        return None
    try:
        v = x if isinstance(x, Decimal) else Decimal(str(x)) if isinstance(x, str) else x
        if isinstance(v, Decimal):
            return v if v.is_finite() else None
        return v if isfinite(v) else None
    except (TypeError, ValueError, ArithmeticError):
        return None


def decompose(early, late):
    e, l = _num(early), _num(late)
    if e is None or l is None:
        return dict.fromkeys(FIELDS)
    try:
        e, l = (Decimal(str(e)), Decimal(str(l))) if isinstance(e, Decimal) != isinstance(l, Decimal) else (e, l)
    except ArithmeticError:
        return dict.fromkeys(FIELDS)
    zero = e * 0
    return dict(
        missed_profit=max(zero, l - max(zero, e)),
        gain_reduction=max(zero, max(zero, e) - max(zero, l)),
        avoided_loss=max(zero, min(zero, e) - l),
        loss_reduction=max(zero, min(zero, l) - min(zero, e)),
        early_minus_late=e - l,
        late_minus_early=l - e,
    )
