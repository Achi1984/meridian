"""Reference calculation for overlapping lower-tail days."""

import math
import statistics


def tails(a, b):
    """Return tail size, shared days, and the two cross-tail means."""
    if not a or len(a) != len(b):
        raise ValueError("return lists must be nonempty and equally long")
    if not all(math.isfinite(value) for values in (a, b) for value in values):
        raise ValueError("returns must be finite")

    k = (len(a) + 19) // 20
    a_days = sorted(range(len(a)), key=lambda i: (a[i], i))[:k]
    b_days = sorted(range(len(b)), key=lambda i: (b[i], i))[:k]
    return (
        k,
        len(set(a_days) & set(b_days)),
        statistics.mean(b[i] for i in a_days),
        statistics.mean(a[i] for i in b_days),
    )
