"""Exploratory V12.168 screen on 24 consecutive daily net PnLs per rule.

Use eight nonoverlapping three-day blocks anchored to day one. The one-sided
null is a probability of a strictly profitable block no greater than 1/2.
With independent blocks under that null, the Binomial(8, 1/2) upper tail is
conservative even with idle days, zero blocks and unequal success probabilities.
Dependence within a block is unrestricted. Dependence across blocks could
invalidate inference. This tests sign consistency, not positive expected PnL.

Holm controls the five-rule family within one fixed screen under arbitrary
dependence across rules. It does not cover repeated nightly looks, earlier
trials or selection of the window. No automatic promotion or order authority.
"""
from math import comb, fsum, isfinite

METHOD = 'Einseitiger Vorzeichentest, 8 × 3 Tage, Nullblöcke ohne Gewinn, Holm über 5 Regeln'
DAYS = 24
WIDTH = 3
BLOCKS = DAYS // WIDTH
FAMILY = 5


def _tail(days):
    if (not isinstance(days, (list, tuple)) or len(days) != DAYS
            or any(type(x) not in (int, float) or not isfinite(x) for x in days)):
        raise ValueError('expected 24 finite daily net amounts including idle zeros')
    wins = sum(fsum(days[i:i+WIDTH]) > 0 for i in range(0, DAYS, WIDTH))
    return sum(comb(BLOCKS, k) for k in range(wins, BLOCKS+1)) / (2**BLOCKS)


def score(series):
    """Return one row per prespecified strategy, retaining the supplied order."""
    if (not isinstance(series, dict) or len(series) != FAMILY
            or any(not isinstance(name, str) or not name.strip() for name in series)):
        raise ValueError('expected all five named strategies')
    raw = {name: _tail(days) for name, days in series.items()}
    adjusted = {}
    high = 0.
    for rank, name in enumerate(sorted(raw, key=raw.get)):
        high = min(1., max(high, (FAMILY-rank)*raw[name]))
        adjusted[name] = high
    return {name: dict(p=raw[name], adjusted=adjusted[name], method=METHOD,
                       passed=adjusted[name] <= .05 and fsum(days) > 0)
            for name, days in series.items()}
