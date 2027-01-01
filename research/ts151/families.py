"""Research targets only. Daily UTC labels denote completed observation days."""
import numpy as np
import pandas as pd

# Minimum rows, exact schema for fixed universes, calendar-day requirement.
_SPEC = {
    "TS11": (61, ("BTC", "ETH"), True),
    "TS16": (21, ("BTC",), True),
    "TS21": (127, ("SPY", "QQQ", "GLD"), False),
    "TS26": (7, ("BTC_FUNDING",), True),
    "TS31": (29, None, True),
}


def _window(model, observations, asof):
    n, columns, daily = _SPEC[model]
    t = pd.Timestamp(asof)
    idx = observations.index
    if (not isinstance(idx, pd.DatetimeIndex) or str(idx.tz) != "UTC"
            or str(t.tz) != "UTC" or pd.isna(t) or t != t.normalize()
            or idx.hasnans or not idx.is_monotonic_increasing or not idx.is_unique
            or not idx.equals(idx.normalize()) or not observations.columns.is_unique):
        raise ValueError("Expected sorted, unique UTC day labels and unique tickers")
    frame = observations.loc[:t].tail(n)
    if len(frame) != n or frame.index[-1] != t:
        raise ValueError("Insufficient or stale history")
    if daily:
        if frame.index[0] != t - pd.Timedelta(days=n - 1):
            raise ValueError("Missing daily observations")
    elif (frame.index.dayofweek >= 5).any() or frame.index.to_series().diff().max() > pd.Timedelta(days=4):
        raise ValueError("Check ETF session calendar")
    if columns is None:
        if (len(frame.columns) < 10 or not all(isinstance(s, str) and s.strip()
                                               for s in frame.columns)):
            raise ValueError("Need at least ten eligible instruments")
        frame = frame.sort_index(axis=1)
    else:
        if set(frame.columns) != set(columns):
            raise ValueError("Wrong universe")
        frame = frame.loc[:, list(columns)]
    if not all(dtype.kind in "iuf" for dtype in frame.dtypes):
        raise ValueError("Numeric observations required")
    x = frame.astype(float)
    if not np.isfinite(x.values).all() or (model != "TS26" and (x <= 0).any().any()):
        raise ValueError("Nonfinite input or invalid price")
    return x


def _fade(series):
    history = series.iloc[:-1]
    sigma = history.std(ddof=1)
    if sigma <= 1e-12:
        return 0.0
    z = (series.iloc[-1] - history.mean()) / sigma
    return -float(np.sign(z)) if abs(z) >= 2 else 0.0


def signal(model, observations, asof):
    """Use only the completed window up to asof. Zero weight means cash."""
    x = _window(model, observations, asof)
    if model == "TS26":
        # Positive funding is paid by longs. Targets are dollar-neutral at entry.
        size = 0.5 if x.BTC_FUNDING.sum() > 0 else 0.0
        return pd.Series({"BTC_SPOT": size, "BTC_PERP": -size})
    log = np.log(x)
    if model == "TS11":
        size = 0.5 * _fade(log.ETH - log.BTC)
        return pd.Series({"BTC": -size, "ETH": size})
    if model == "TS16":
        return pd.Series({"BTC": _fade(log.BTC)})
    momentum = log.iloc[-1] - log.iloc[0]
    weights = pd.Series(0.0, index=x.columns)
    if model == "TS21":
        if momentum.max() > 0 and (momentum == momentum.max()).sum() == 1:
            weights[momentum.idxmax()] = 1.0
        return weights
    returns = log.diff().iloc[1:]
    vol = returns.std()
    score = momentum.rank() + (-vol).rank()
    ranks = score.sort_values()
    if ranks.iloc[1] == ranks.iloc[2] or ranks.iloc[-2] == ranks.iloc[-3]:
        return weights
    order = ranks.index
    weights.loc[order[:2]] = -0.25
    weights.loc[order[-2:]] = 0.25
    risk = (returns @ weights).std() * np.sqrt(365)
    return weights * (0.10 / risk) if risk > 0.10 else weights
