"""WS06–10. All dates are calendar days in UTC. No trading or parameter search."""
import numpy as np
import pandas as pd

LAST = pd.Timestamp("2026-12-31", tz="UTC")
DAY = pd.Timedelta(days=1)
# direction, comparison offset, max age of latest observation, baseline tolerance (days)
RULES = {
    "WALCL": (1, pd.DateOffset(months=3), 14, 7),
    "M2SL": (1, pd.DateOffset(months=3), 75, 31),
    "VIXCLS": (-1, pd.Timedelta(days=21), 7, 7),
    "BAMLH0A0HYM2": (-1, pd.Timedelta(days=21), 7, 7),
}


def _day(value):
    dt = pd.Timestamp(value)
    dt = dt.tz_localize("UTC") if dt.tz is None else dt.tz_convert("UTC")
    if pd.isna(dt) or dt > LAST or dt != dt.normalize():
        raise ValueError("Only UTC dates through 2026 allowed")
    return dt


def download(start, end, api_key, get=None):
    """Fetch ALFRED observation periods, including pre-window history. Pass a FRED key.
    Returns FRED series_id,date,realtime_start,realtime_end,value, usable by scores.
    """
    begin, stop = _day(start) - pd.Timedelta(days=240), _day(end)
    if stop < _day(start) or not api_key:
        raise ValueError("Invalid date range or missing FRED key")
    if get is None:
        import requests
        get = requests.get
    rows = []
    for sid in RULES:
        params = dict(api_key=api_key, series_id=sid, file_type="json", output_type=1,
                      observation_start=str(begin.date()), observation_end=str(stop.date()),
                      realtime_start=str(begin.date()), realtime_end=str(stop.date()),
                      offset=0, limit=100000)
        while True:
            try:
                response = get("https://api.stlouisfed.org/fred/series/observations",
                               params=params.copy(), timeout=30, allow_redirects=False)
                response.raise_for_status()
                page = response.json()
            except Exception:
                # Request exceptions may contain a URL with the key.
                raise RuntimeError(f"FRED request failed for {sid}") from None
            if int(page["offset"]) != params["offset"] or not page["observations"]:
                raise ValueError(f"Missing FRED observations for {sid}")
            rows.extend(dict(r, series_id=sid) for r in page["observations"])
            params["offset"] += len(page["observations"])
            if params["offset"] >= int(page["count"]):
                break
    return pd.DataFrame(rows)


def _index(dates):
    if not isinstance(dates, pd.DatetimeIndex) or dates.hasnans or str(dates.tz) != "UTC":
        raise ValueError("Expected UTC DatetimeIndex")
    if not dates.is_unique or not dates.is_monotonic_increasing or not len(dates):
        raise ValueError("Expected unique, increasing dates")
    if not dates.equals(dates.normalize()) or dates.max() > LAST:
        raise ValueError("Invalid UTC day or 2027 lock")


def scores(vintages, dates):
    """Use only the prior UTC day's ALFRED snapshot at each decision.
    Input columns series_id, date (observation), realtime_start (release), value
    and optional inclusive realtime_end (default until next revision). Dates are
    YYYY-MM-DD. A dot denotes missing data. Latest and baseline are both as-of.
    Missing or stale components invalidate the composite. No backfill.
    """
    _index(dates)
    data = vintages.copy()
    for col in ("date", "realtime_start"):
        data[col] = pd.to_datetime(data[col], utc=True)
        if data[col].isna().any() or (data[col] > LAST).any() or (data[col] != data[col].dt.normalize()).any():
            raise ValueError("Invalid or locked vintage")
    keys = ["series_id", "date", "realtime_start"]
    if data.duplicated(keys).any():
        raise ValueError("Ambiguous vintage")
    data = data.sort_values(keys)
    nxt = data.groupby(keys[:2]).realtime_start.shift(-1)
    data["until"] = (nxt - DAY).fillna(LAST)
    if "realtime_end" in data:
        end = pd.to_datetime(data.realtime_end.replace("9999-12-31", "2026-12-31"), utc=True)
        if end.isna().any() or (end < data.realtime_start).any():
            raise ValueError("Invalid vintage interval")
        data["until"] = data["until"].where(data.until <= end, end)
    data["value"] = pd.to_numeric(data.value.replace(".", np.nan), errors="raise")
    result = pd.DataFrame(index=dates)
    for sid, (sign, offset, max_age, tolerance) in RULES.items():
        subset = data.loc[data.series_id == sid]
        obs = pd.DatetimeIndex(subset.date)
        first = pd.DatetimeIndex(subset.realtime_start)
        last = pd.DatetimeIndex(subset.until)
        values = subset.value.to_numpy(dtype=float)
        signal = np.full(len(dates), np.nan)
        for i, t in enumerate(dates - DAY):
            live = (first <= t) & (last >= t) & (obs <= t) & np.isfinite(values)
            ix = np.flatnonzero(live)
            if not len(ix) or t - obs[ix[-1]] > max_age * DAY:
                continue
            target = obs[ix[-1]] - offset
            base = np.flatnonzero(live & (obs <= target))
            if len(base) and target - obs[base[-1]] <= tolerance * DAY:
                signal[i] = sign * np.sign(values[ix[-1]] - values[base[-1]])
        result[sid] = signal
    result["liquidity"] = result[["WALCL", "M2SL"]].mean(axis=1, skipna=False)
    result["score"] = result[list(RULES)].mean(axis=1, skipna=False)
    return result


def exposure(score):
    """WS10 target multiplier. Apply before trading costs and capacity constraints."""
    _index(score.index)
    if not score.between(-1, 1).all():
        raise ValueError("Missing or invalid macro score")
    return pd.Series(np.where(score < 0, 0.5, 1.0), index=score.index)


def diagnostics(score, returns):
    """WS09 descriptive overlapping forward returns by regime, no tuning.
    Decimal daily returns indexed by START day. Only complete windows included.
    """
    _index(returns.index)
    if not score.index.equals(returns.index) or not (returns.index.to_series().diff().dropna() == DAY).all():
        raise ValueError("Daily aligned panel required")
    if not np.isfinite(returns).all() or (returns < -1).any():
        raise ValueError("Invalid daily returns")
    regime = exposure(score)
    rows = []
    for h in (7, 14, 30, 60):
        fwd = (1 + returns).rolling(h).apply(np.prod, raw=True).shift(1-h) - 1
        for scale in (0.5, 1.0):
            x = fwd[regime == scale].dropna()
            rows.append(dict(horizon=h, exposure=scale, n=len(x),
                             mean=x.mean(), downside=(x < 0).mean()))
    return pd.DataFrame(rows)
