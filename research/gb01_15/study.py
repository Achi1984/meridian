"""Research only. All times are UTC minute opens."""

from pathlib import Path
import pandas as pd, numpy as np, json

D = Path("data")


def minute(t):
    return pd.Timestamp(t, tz="UTC").value // 60000000000


LOCK = minute("2027-01-01")


def check(t):
    if len(t) == 0 or max(t) >= LOCK or min(t) < minute("2023-01-01"):
        raise ValueError("date lock")


def load(s, period):
    suffix = {"event": "2026-12-2?", "top": "2026-11", "history": "????-??"}[period]
    files = sorted(D.glob(s + "USDT-1m-" + suffix + ".zip"))
    if not files or any(f.name.split("-1m-")[1][:4] >= "2027" for f in files):
        raise ValueError("archive")
    a = pd.concat([pd.read_csv(f, usecols=[0, 1, 2, 3, 4, 5, 9]) for f in files])
    a.index = a.open_time // 60000
    check(a.index)
    if period == "history" and len(files) != 35:
        raise ValueError("missing months")
    if a.index.has_duplicates or not a.index.is_monotonic_increasing:
        raise ValueError("order")
    return a


def rates(s, p):
    if p == "event":
        a = pd.read_json(D / (s + ".json"))
        t = a.fundingTime.to_numpy() // 60000
        r = a.fundingRate.to_numpy()
    else:
        files = sorted(
            D.glob(
                s
                + "USDT-fundingRate-"
                + ("2026-11" if p == "top" else "????-??")
                + ".zip"
            )
        )
        if any(f.name.split("-fundingRate-")[1][:4] >= "2027" for f in files):
            raise ValueError("date lock")
        a = pd.concat([pd.read_csv(f) for f in files])
        t = a.calc_time.to_numpy() // 60000
        r = a.last_funding_rate.to_numpy()
    check(t)
    if not np.isfinite(r).all() or (np.diff(t) <= 0).any():
        raise ValueError("funding")
    return t, r


def signals(a, b):
    v = a.volume.shift().rolling(30).mean()
    h = a.high.shift().rolling(15).max()
    l = a.low.shift().rolling(15).min()
    side = (a.close > h).astype(int) - (a.close < l).astype(int)
    return side.where(
        (v > 0)
        & (a.volume >= 2.5 * v)
        & (a.index.to_series().diff(30) == 30)
        & b.notna(),
        0,
    )


def outcome(o, h, l, c, i, d, trail):
    entry = o[i]
    stop = -0.015
    for start in range(i, len(c), 512):
        sl = slice(start, start + 512)
        good, bad = (h[sl], l[sl]) if d == 1 else (l[sl], h[sl])
        g = d * (good / entry - 1)
        if trail:
            new = np.maximum.accumulate(np.r_[stop, np.where(g >= 0.01, 0, stop)])
            stop = new[-1]
            thresh = new[:-1]
        else:
            thresh = stop
        hit = d * (bad / entry - 1) <= thresh + 1e-12
        win = g >= 0.018 - 1e-12
        ix = np.flatnonzero(hit | win)
        if len(ix):
            k = ix[0]
            j = start + k
            ret = (
                min(float(thresh[k] if trail else stop), d * (o[j] / entry - 1))
                if hit[k]
                else 0.018
            )
            return j, ret, bool(hit[k] and win[k]), "stop" if hit[k] else "tp"
    return len(c) - 1, d * (c[-1] / entry - 1), False, "end"


def generate(s, p, btc):
    a = load(s, p)
    t = a.index.to_numpy()
    b = btc.close.diff(15).where(btc.index.to_series().diff(15) == 15).reindex(a.index)
    regime = (
        btc.close.diff(1440)
        .where(btc.index.to_series().diff(1440) == 1440)
        .reindex(a.index)
    )
    side = signals(a, b).to_numpy()
    lo, hi = {
        "event": ("2026-12-21 01:30", "2026-12-23 01:30"),
        "history": ("2024-01-01", "2026-12-01"),
        "top": ("2026-11-01", "2026-12-01"),
    }[p]
    n = t.searchsorted(minute(hi))
    if n == 0 or t[n - 1] != minute(hi) - 1:
        raise ValueError("end coverage")
    ft, fr = rates(s, p)
    gaps = np.r_[0, np.cumsum(np.diff(t) != 1)]
    o, h, l, c, v, buy = [
        a[x].to_numpy()[:n]
        for x in ("open", "high", "low", "close", "volume", "taker_buy_volume")
    ]
    oi = {}
    if p == "event":
        m = pd.concat(
            [pd.read_csv(f) for f in sorted(D.glob(s + "USDT-metrics-2026-12-2?.zip"))]
        )
        mt = pd.to_datetime(m.create_time, utc=True).astype("int64") // 60000000000
        check(mt)
        oi = dict(zip(mt, m.sum_open_interest))
    rows = []
    for k in np.flatnonzero(side[: n - 1]):
        i = k + 1
        if t[k] < minute(lo) or t[i] != t[k] + 1:
            continue
        d = int(side[k])
        ok = d * b.iloc[k] >= 0
        if p == "top" and not ok:
            continue
        u = t[k] // 5 * 5
        rising = oi.get(u, np.nan) > oi.get(u - 5, np.nan)
        edge = max(h[k - 15 : k]) if d == 1 else min(l[k - 15 : k])
        failed = (
            bool(d * (c[k + 5] - edge) <= 0)
            if k + 5 < n and gaps[k] == gaps[k + 5]
            else None
        )
        for trail in ([False, True] if ok and p != "top" else [False]):
            j, r, amb, reason = outcome(o, h, l, c, i, d, trail)
            if gaps[j] != gaps[i]:
                raise ValueError("gap inside position")
            x, y = ft.searchsorted([t[i], t[j]], side="right")
            if x == 0:
                continue
            if (
                t[i] - ft[x - 1] > 480
                or t[j] - ft[y - 1] > 480
                or (y > x and (np.diff(ft[x - 1 : y]) > 480).any())
            ):
                raise ValueError("funding gap")
            funding = d * np.dot(fr[x:y], c[t.searchsorted(ft[x:y]) - 1] / o[i])
            rows.append(
                (
                    s,
                    t[k],
                    t[i],
                    t[j],
                    d,
                    ok,
                    trail,
                    d * (buy[k] / v[k] - 0.5) > 0,
                    rising,
                    np.sign(regime.iloc[k]),
                    failed,
                    r,
                    funding,
                    amb,
                    reason,
                    o[i],
                )
            )
    return pd.DataFrame(
        rows,
        columns="s signal start end d btc trail flow oi regime failed r funding ambiguous reason price".split(),
    )


def select(df, variant="base", omit=None):
    f = df[(df.trail == (variant == "trail")) & (df.s != omit)]
    if variant != "noBTC":
        f = f[f.btc]
    if variant in ("flow", "oi"):
        f = f[f[variant]]
    if variant in ("long", "short"):
        f = f[f.d == (1 if variant == "long" else -1)]
    f = f.sort_values(["start", "s"])
    keep = []
    free = -1
    for ix, t, end in zip(f.index, f.start, f.end):
        if t > free:
            keep.append(ix)
            free = end
    return f.loc[keep].copy()


def net(f, m=1):
    # 5 bp fee, 1 bp half spread, 2 bp slippage per side; stress adverse funding only
    return (
        f.r
        - 0.0008 * m * (2 + f.d * f.r)
        - f.funding
        - (m - 1) * f.funding.clip(lower=0)
    )


def stats(f, m=1, lev=1, drop=0):
    a = net(f, m) * lev
    if drop:
        a = a.drop(a.nlargest(drop).index)
    eq = np.r_[1, (1 + a.clip(lower=-1)).cumprod()]
    return dict(
        n=len(a),
        win=round(float((a > 0).mean()), 4) if len(a) else None,
        final=round(1000 * eq[-1], 4),
        dd=round(float(max(1 - eq / np.maximum.accumulate(eq))), 5),
        mean_bp=round(a.mean() * 1e4, 3) if len(a) else None,
    )


def report(df, p):
    f = select(df)
    best = net(f).groupby(f.s).sum().idxmax()
    z = {
        v: stats(select(df, v))
        for v in ["base", "long", "short"]
        + ([] if p == "top" else ["noBTC", "flow", "trail"])
        + (["oi"] if p == "event" else [])
    }
    z.update(
        best=best,
        withoutBest=stats(select(df, omit=best)),
        without5=stats(f, drop=5),
        double=stats(f, 2),
        triple=stats(f, 3),
        ambiguous=int(f.ambiguous.sum()),
        raw=int((df.btc & ~df.trail).sum()),
        fail5=float(f.failed.dropna().mean()),
        leverage={str(l): stats(f, lev=l) for l in [2, 3, 5, 10]},
        groups={
            g: {str(k): stats(v) for k, v in f.groupby(key)}
            for g, key in [
                ("regime", f.regime),
                ("side", f.d),
                ("year", pd.to_datetime(f.start, unit="m").dt.year),
            ]
        },
    )
    if p == "event":
        q = df[(df.signal == minute("2026-12-22 22:25")) & (df.s == "ONDO") & ~df.trail]
        z["ondo"] = json.loads(q.to_json(orient="records"))
        z["accepted"] = bool(len(q.index.intersection(f.index)))
    f.assign(net=net(f)).to_csv(p + "_trades.csv", index=False)
    return z


if __name__ == "__main__":
    import sys

    for p in sys.argv[1:]:
        btc = load("BTC", p)
        names = (
            [s[:-4] for s in json.loads(Path("coins.json").read_text())]
            if p == "top"
            else ["BCH", "ONDO", "OP"]
        )
        frames = []
        missing = {}
        for s in names:
            try:
                frames.append(generate(s, p, btc))
            except (ValueError, FileNotFoundError) as e:
                if p != "top" or "lock" in str(e) or "archive" in str(e):
                    raise
                missing[s] = str(e)
        df = pd.concat(frames, ignore_index=True)
        df.to_pickle(p + ".pkl")
        z = report(df, p)
        z["missing"] = missing
        Path(p + ".json").write_text(json.dumps(z, indent=2, allow_nan=False))
        print(p, z["base"], z["raw"], missing, flush=True)
