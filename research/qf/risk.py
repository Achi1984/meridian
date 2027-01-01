"""QF04–09. Fixed research protocol, no orders or tuning.

Inputs are contiguous daily portfolio returns in decimal units, with concurrent
positions already aggregated. Net includes fees, slippage and signed funding.
Cost is the nonnegative drag to charge once more in the double-cost scenario.
Weeks are disjoint groups of seven days from the first observation. Partial
tails contribute only to simulation. Remove five highest compounded weeks
(stable ties, earliest first) for the retrospective sensitivity check. Remaining
days are concatenated, so block samples can cross the resulting gaps.

Conditional on variance v, weekly arithmetic returns are modelled as iid
Gaussian with mean m, m|v ~ N(0,v/4), v ~ InvGamma(3,0.005), i.e. four
zero-return prior weeks and prior RMS weekly volatility 5%. This is a working
model, not a correction for strategy selection or serial dependence.

Stationary bootstrap restarts uniformly with probability 1/7 each day,
otherwise advancing cyclically. Paths have 365 days and unit starting equity.
A daily loss >=100% exhausts equity permanently. This omits intraday margin
calls. No extrapolation to shocks absent from the sample.

weekly_risk instead takes complete weekly observations, restarts with
probability 1/4 per week and simulates 52 weeks. All drawdowns and streaks
are then sampled at week boundaries. In either mode, double cost is a static
drag approximation without re-execution. Weekly returns in that scenario
are floored at -100% before fitting the posterior.
"""
import numpy as np
from scipy.special import stdtr


def _estimate(weekly):
    n = len(weekly)
    sample_mean = weekly.mean()
    strength = 4 + n
    mean = sample_mean * n / strength
    shape = 3 + n / 2
    scale = .005 + .5 * (((weekly - sample_mean) ** 2).sum()
                         + 4 * n / strength * sample_mean ** 2)
    se = np.sqrt(scale / (shape * strength))
    return dict(weeks=n, mean=float(mean), empirical=float(sample_mean),
                p_positive=float(stdtr(2 * shape, mean / se)))


def _weeks(days):
    gross = np.maximum(0, 1 + days)
    return gross[:len(days) // 7 * 7].reshape(-1, 7).prod(axis=1) - 1


def _simulate(days, weekly=False):
    horizon, restart = (52, .25) if weekly else (365, 1 / 7)
    rng = np.random.default_rng(3261)
    count = 10_000
    index = rng.integers(len(days), size=count)
    equity = np.zeros(count)  # log equity, zero at inception
    peak = np.zeros(count)
    drawdown = np.zeros(count)
    streak = np.zeros(count, dtype=int)
    longest = np.zeros_like(streak)
    with np.errstate(divide="ignore"):
        increments = np.log(np.maximum(0, 1 + days))
    for day in range(horizon):
        if day:
            index = np.where(rng.random(count) < restart,
                             rng.integers(len(days), size=count),
                             (index + 1) % len(days))
        move = increments[index]
        streak = np.where((move < 0) & np.isfinite(equity), streak + 1, 0)
        longest = np.maximum(longest, streak)
        equity += move
        peak = np.maximum(peak, equity)
        drawdown = np.maximum(drawdown, -np.expm1(equity - peak))
    return dict({"weeks" if weekly else "days": horizon},
                paths=count, p_loss=float((equity < 0).mean()),
                p_drawdown_gt_20=float((drawdown > .2).mean()),
                p_ruin=float(np.isneginf(equity).mean()),
                drawdown_p95=float(np.quantile(drawdown, .95)),
                mean_longest_losing_streak=float(longest.mean()))


def _scenario(days, aggregated=False):
    weekly = np.maximum(-1, days) if aggregated else _weeks(days)
    posterior = _estimate(weekly)
    posterior["checkpoints"] = [_estimate(weekly[:k])
                                for k in range(4, len(weekly) + 1, 4)]
    return {"weeks" if aggregated else "days": len(days),
            "posterior": posterior, "simulation": _simulate(days, aggregated)}


def risk(net, cost):
    """Report unmodified, doubled-cost and retrospective exclusion scenarios."""
    return _report(net, cost, False)


def weekly_risk(net, cost):
    """As risk(), for complete weekly returns and weekly cost drag."""
    return _report(net, cost, True)


def _report(net, cost, aggregated):
    width = 1 if aggregated else 7
    net, cost = np.asarray(net, dtype=float), np.asarray(cost, dtype=float)
    if (net.ndim != 1 or cost.shape != net.shape or len(net) < 6 * width
            or not np.isfinite(net).all() or not np.isfinite(cost).all()
            or np.any(net < -1) or np.any(cost < 0)):
        raise ValueError("Need >=6 full weeks of aligned finite returns >=-1 and costs >=0")
    weekly = net if aggregated else _weeks(net)
    top = np.argsort(-weekly, kind="stable")[:5]
    keep = ~np.isin(np.arange(len(net)) // width, top)
    return dict(base=_scenario(net, aggregated),
                double_cost=_scenario(net - cost, aggregated),
                removed_weeks_one_based=(top + 1).tolist(),
                without_best_five=_scenario(net[keep], aggregated))
