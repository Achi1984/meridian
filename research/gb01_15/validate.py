"""Descriptive GB13–15. No selection on the evaluation period."""

from statistics import NormalDist
from pathlib import Path
import pandas as pd, numpy as np, json
from study import *

N = NormalDist()


def metrics(r, trials):
    if (
        not r.index.is_monotonic_increasing
        or r.index.has_duplicates
        or r.index.max() >= pd.Timestamp("2027-01-01")
        or not np.isfinite(r).all().all()
        or trials < r.shape[1]
    ):
        raise ValueError("input")
    a, b = r.loc[:"2019"], r.loc["2020":]
    if min(len(a), len(b)) < 252 or (a.std() == 0).any() or (b.std() == 0).any():
        raise ValueError("sample")
    sr = a.mean() / a.std()
    z = (1 - 0.57721566) * N.inv_cdf(1 - 1 / trials) + 0.57721566 * N.inv_cdf(
        1 - 1 / (trials * np.e)
    )
    # Estimated dispersion from available daily SRs, bounded below by iid null SE.
    bench = max(sr.std(), 1 / np.sqrt(len(a) - 1)) * z

    def se(x):
        s = x.mean() / x.std()
        return np.sqrt((1 - x.skew() * s + (x.kurt() + 2) * s * s / 4) / (len(x) - 1))

    dsr = ((sr - bench) / se(a)).map(N.cdf)
    drift = (b.mean() / b.std() - sr) / np.sqrt(se(a) ** 2 + se(b) ** 2)
    order = sr.sort_values(ascending=False).index
    keep = []
    for k in order:
        if all(a[k].corr(a[j]) <= 0.7 for j in keep):
            keep.append(k)
    w = 1 / a[keep].std()
    w = w / w.sum()
    # Initial allocation, drift thereafter. No rebalancing or new orders.
    equity = (1 + b[keep]).cumprod() @ w
    return dict(
        trials=trials,
        annual_sr=(sr * np.sqrt(252)).to_dict(),
        dsr=dsr.to_dict(),
        drift_z=drift.to_dict(),
        alarm=drift[drift < -2].index.tolist(),
        correlation=a.corr().to_dict(),
        weights=w.to_dict(),
        diagnostic_final=equity.iloc[-1] * 1000,
        diagnostic_dd=float((1 - equity / equity.cummax().clip(lower=1)).max()),
    )


if __name__ == "__main__":
    r = pd.read_csv("prior.csv", index_col=0, parse_dates=True)
    Path("validation.json").write_text(
        json.dumps([metrics(r, n) for n in (41, 130)], indent=2, allow_nan=False)
    )
