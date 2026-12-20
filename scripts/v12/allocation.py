"""LS23–25. Research on aligned daily net simple returns of fixed paper accounts.

All accounts remain in cash for the same 14-day warm-up. Empirical tail
estimates on such short series are exploratory. All weights are set before observing the day's returns. Cash earns zero.
A daily remix of standalone returns ignores switching costs, execution capacity
and intraday drawdowns. It neither resizes orders nor modifies paper accounts.
"""
from math import fsum, isfinite
from random import Random

WINDOW = 60
WARMUP = 14
MIN_ACTIVE = 5
DRAWS = 32


def _es(returns, percent):
    """Empirical worst-tail loss, prorating the last observation (including ties)."""
    ordered = sorted(returns)
    full, part = divmod(len(ordered) * percent, 100)
    tail = 100 * fsum(ordered[:full])
    if part:
        tail += part * ordered[full]
    return max(0., -tail / (len(ordered) * percent))


def _drawdown(returns):
    equity = peak = 1.
    worst = 0.
    for r in returns:
        equity *= 1 + r
        peak = max(peak, equity)
        worst = max(worst, 1 - equity / peak)
    return worst


def _kelly(returns):
    """Quarter of the unlevered empirical optimum of mean log(1 + f*r)."""
    if fsum(returns) <= 0:
        return 0.
    lo, hi = 0., 1.
    for _ in range(32):
        mid = (lo + hi) / 2
        if fsum(r / (1 + mid * r) for r in returns) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 8


def _thompson(histories, eligible, rng):
    """Average 32 posterior winner allocations, including cash at score zero.

    Dirichlet(1,...,1) Bayesian bootstrap using common day weights across
    strategies to preserve joint outcomes. Score in daily return units.
    """
    wins = [0] * len(histories)
    n = len(histories[0])
    penalties = {j: _drawdown(histories[j]) / n for j in eligible}
    if eligible:
        for _ in range(DRAWS):
            samples = [rng.expovariate(1.) for _ in range(n)]
            total = fsum(samples)
            best = 0.
            winners = []
            for j in eligible:
                mean = fsum(s*r for s, r in zip(samples, histories[j])) / total
                score = mean - penalties[j]
                if score > best:
                    winners, best = [j], score
                elif score == best and score > 0:
                    winners.append(j)
            for winner in winners:
                wins[winner] += 1 / len(winners)
    return [min(.4, w / DRAWS) for w in wins]


def _dot(weights, returns):
    return fsum(w*r for w, r in zip(weights, returns))


def allocate(curves, start=1000.):
    """Return one independent simulation per policy. Diagnostics concern last weights.

    Each key identifies a fixed strategy. Supply identical dates in increasing
    UTC order, 0 for actual flat days. Missing data must never become zero.
    Weights follow the sorted names. An empty history means no allocation.
    """
    if (not isinstance(curves, dict) or not curves or
            any(not isinstance(k, str) or not k.strip() for k in curves) or
            type(start) not in (int, float) or not isfinite(start) or start <= 0):
        raise ValueError('invalid allocation inputs')
    names = sorted(curves)
    series = [curves[k] for k in names]
    if (any(not isinstance(s, (list, tuple)) for s in series) or
            len({len(s) for s in series}) != 1 or
            any(type(r) not in (float, int) or not isfinite(r) or r < -1
                for s in series for r in s)):
        raise ValueError('aligned finite daily net returns required')
    count = len(names)
    equal = [1 / count] * count
    cash = [0.] * count
    rng = Random(12025)
    result = {k: dict(equity=start, daily=[], weights=cash.copy(),
                      diagnostics=dict(names=names, history_days=0, cash=1.,
                                       warmup_days=WARMUP, exploratory=True))
              for k in ('Equal', 'LS23', 'LS24', 'LS25')}
    for day, current in enumerate(zip(*series)):
        n = min(day, WINDOW)
        weights = dict(Equal=cash, LS23=cash, LS24=cash, LS25=cash)
        if n >= WARMUP:
            weights['Equal'] = equal
            histories = [s[day-n:day] for s in series]
            portfolio = [_dot(equal, row) for row in zip(*histories)]
            es95 = _es(portfolio, 5)
            scale = .01 / es95 if es95 > .01 else 1.
            weights['LS23'] = [w * scale for w in equal]
            result['LS23']['diagnostics'].update(
                equal_es95=es95, equal_es99=_es(portfolio, 1), scale=scale)
            eligible = [j for j, s in enumerate(histories) if sum(r != 0 for r in s) >= MIN_ACTIVE]
            raw = [_kelly(s) if j in eligible else 0. for j, s in enumerate(histories)]
            total = max(1., fsum(raw))
            weights['LS24'] = [w / total for w in raw]
            weights['LS25'] = _thompson(histories, eligible, rng)
            for k in ('LS24', 'LS25'):
                result[k]['diagnostics']['eligible'] = [names[j] for j in eligible]
        for k, row in result.items():
            w = weights[k] if row['equity'] > 0 else cash
            r = _dot(w, current)
            row['equity'] *= 1 + r
            if not isfinite(row['equity']):
                raise ValueError('nonfinite equity')
            row['daily'].append(r)
            row['weights'] = w.copy()
            row['diagnostics'].update(history_days=n, cash=max(0., 1 - fsum(w)))
    for row in result.values():
        row['drawdown'] = _drawdown(row['daily'])
    return result
