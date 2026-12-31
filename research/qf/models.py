"""QF10–18, fixed daily diagnostics, no trading or parameter search.

Inputs are split-adjusted, synchronized arithmetic returns, decimal units,
oldest first. Caller verifies timestamps and missing sessions. All diagnostics
are available *after* the final close. No orders, PnL or assumed execution.
QF10–11: 60-day initial second moment, fixed GARCH(1,1) .05/.90 vs
EWMA .94, squared variance error, 1% daily target and 1x cap for next day.
QF12–13: zero-intercept rolling 60-day regression vs random-walk beta
(Q=.0001 per day, R=frozen initial residual MSE, initial variance .25).
Use the prior beta with same-close market return for attribution, not a
tradable forecast. Sum 20 most recent residuals, no compounding.
QF14–16: one-day lag Pearson in both directions and synchronous Pearson
over latest 60 pairs. Associations are descriptive, with no lag selection.
QF17: factor-implied return gap, standardized against 60 prior innovations.
QF18: joint research readout only on explicit independent approval of both
models. Caller owns evidence verification. Never derive approval from fit.
"""
import numpy as np


def _corr(a, b):
    if np.ptp(a) == 0 or np.ptp(b) == 0:
        return None
    return float(np.corrcoef(a, b)[0, 1])


def _beta(a, m):
    energy = m @ m
    if energy < 1e-12:
        raise ValueError("unidentifiable market beta")
    return float((a @ m) / energy)


def _size(v):
    return float(min(1., .01 / np.sqrt(max(v, 1e-12))))


def models(asset, market, *, independently_approved=()):
    """At least 121 synchronized days, including 60 for initialization."""
    a, m = (np.asarray(x, dtype=float) for x in (asset, market))
    if (a.ndim != 1 or a.shape != m.shape or a.size < 121 or
            any(not np.isfinite(x).all() or x.min() <= -1 for x in (a, m))):
        raise ValueError("need >=121 aligned finite returns above -100%")
    base = g = e = float(np.mean(a[:60] ** 2))
    beta = _beta(a[:60], m[:60])
    noise = max(1e-12, np.mean((a[:60] - beta * m[:60]) ** 2))
    p = .25
    gerr, eerr, dyn, ref = [], [], [], []
    for t in range(60, len(a)):
        # Score before updating either model.
        sq = a[t] ** 2
        gerr.append((g - sq) ** 2)
        eerr.append((e - sq) ** 2)
        g = .05 * base + .05 * sq + .90 * g
        e = .06 * sq + .94 * e
        rolling = _beta(a[t-60:t], m[t-60:t])
        prior = beta
        dyn.append(a[t] - prior * m[t])
        ref.append(a[t] - rolling * m[t])
        p += .0001
        gain = p * m[t] / (noise + p * m[t] ** 2)
        beta += gain * dyn[-1]
        p *= 1 - gain * m[t]

    history = dyn[-61:-1]
    sigma = np.std(history, ddof=1)
    z = None if sigma < 1e-12 else float((dyn[-1] - np.mean(history)) / sigma)
    momentum = float(sum(dyn[-20:]))
    joint = None
    if {"garch", "kalman"} <= set(independently_approved):
        joint = {"risk_scaled_residual_20d": _size(g) * momentum}
    return {
        "scored_days": len(dyn),
        "qf10_variance_mse": {"garch": float(np.mean(gerr)), "ewma": float(np.mean(eerr))},
        "qf11_next_fraction": {"garch": _size(g), "ewma": _size(e)},
        "qf12_attribution_mse": {"kalman": float(np.mean(np.square(dyn))),
                                 "rolling": float(np.mean(np.square(ref)))},
        "qf13_residual_20d": {"kalman": momentum, "rolling": float(sum(ref[-20:]))},
        "qf14_market_leads_1d": _corr(m[-61:-1], a[-60:]),
        "qf15_asset_leads_1d": _corr(a[-61:-1], m[-60:]),
        "qf16_correlation_60d": _corr(m[-60:], a[-60:]),
        "qf17_attribution": {"prior_beta": float(prior), "implied_return": float(prior * m[-1]),
                             "gap": float(dyn[-1]), "z": z},
        "qf18_joint": joint,
    }
