"""QF01–03: fixed synthetic volatility model, never a direction signal."""
import numpy as np


def filter_regimes(returns):
    """Forecast before observation, update after close. Lower log loss wins."""
    x = np.asarray(returns, dtype=float)
    if x.ndim != 1 or not len(x) or not np.isfinite(x).all() or np.any(x <= -1):
        raise ValueError("invalid daily returns")
    sd = np.array([.01, .03])
    p = .5
    rows = []
    for r in x:
        logpdf = -.5 * (r / sd)**2 - np.log(sd * np.sqrt(2*np.pi))
        weighted = np.log([1-p, p]) + logpdf
        likelihood = np.logaddexp(*weighted)
        posterior = np.exp(weighted[1] - likelihood)
        rows.append(dict(prior_high=float(p), filtered_high=float(posterior),
                         loss=float(-likelihood),
                         static_loss=float(np.log(2)-np.logaddexp(*logpdf))))
        p = .05 + .9 * posterior
    return rows
