"""PF50 · Referenz für verzögertes Viertel-Kelly (#3611).

returns: bereits abgeschlossene Netto-Nominalrenditen in Dezimalform.
"""
import math

MIN_CASES = 30
FRACTION = 0.25
CAP = 0.03


def weight(returns):
    r = [float(x) for x in returns]
    if len(r) < MIN_CASES:
        return 0.0
    if not all(math.isfinite(x) for x in r):
        raise ValueError("returns müssen endlich sein")
    mean = math.fsum(r) / len(r)
    mean_sq = math.fsum(x * x for x in r) / len(r)
    if mean_sq == 0:
        return 0.0
    return max(0.0, min(CAP, FRACTION * mean / mean_sq))
