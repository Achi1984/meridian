"""M15.64 profit concentration, frozen ledger without replacement trades."""
from math import fsum, isfinite, nan


def concentration(nets):
    """Report percentages of positive net P&L and remaining signed P&L."""
    values = list(nets)
    if not all(isfinite(x) for x in values):
        raise ValueError("Trade P&L must be finite")
    gains = sorted((x for x in values if x > 0), reverse=True)
    pool = fsum(gains)
    losses = [x for x in values if x < 0]
    result = {}
    cuts = [(k, "share%d" % k, "ex%dtrades" % k) for k in (5, 10, 20)]
    cuts.append(((len(values) + 19) // 20, "share_pct", "ex_pct"))
    for count, share, residual in cuts:
        result[share] = (fsum(gains[:count]) / pool) * 100 if pool else nan
        result[residual] = fsum(losses + gains[count:])
    return result
