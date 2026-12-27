"""Independent historical audit of #2776. No orders. Pass offline archive root."""

from pathlib import Path
import numpy as np, pandas as pd, hashlib, zipfile, io, json, math, sys

R = Path(sys.argv[1])
Q = 900000
D = 96 * Q
M = 60000
S = ["ADA", "DOGE", "ETH", "SOL", "XRP"]


def read(p):
    raw = p.read_bytes()
    assert (
        hashlib.sha256(raw).hexdigest()
        == (
            p.with_suffix(".sha256")
            if "metrics-" in p.name
            else Path(str(p) + ".CHECKSUM")
        )
        .read_text()
        .split()[0]
    )
    if "15m-" in p.name:
        d = pd.read_csv(
            io.BytesIO(raw),
            compression="zip",
            header=None,
            usecols=[0, 1, 2, 3, 4, 5],
            names=["open_time", "open", "high", "low", "close", "volume"],
        )
        return d[d.open_time != "open_time"].astype(float).astype({"open_time": int})
    return pd.read_csv(io.BytesIO(raw), compression="zip")


def month(s, m):
    name = f"perp-{s}USDT-15m-{m}.zip"
    return next(
        p
        for p in [
            R / "m195relative/cache" / name,
            R / "m19185" / name[5:],
            R / "m19170" / name,
        ]
        if p.exists()
    )


def series(early):
    start, end = (
        (1640995200000, 1704067200000) if early else (1704067200000, 1796083200000)
    )
    days = np.arange(start, end, D)
    N = len(days)
    months = [f"{y}-{m:02}" for y in [2022, 2023] for m in range(1, 13)]
    phase = []
    conf = {}
    ratios = []
    scores = []
    ret = []
    charges = []
    for s in ["BTC", "ETH"]:
        if early:
            b = pd.concat(
                [read(R / f"m19185/phase/{s}USDT-1d-{m}.zip") for m in months]
            )
            phase.append(np.log(b.close.values / b.open.values))
        else:
            z = np.load(R / f"m193/{s}_perp.npz")
            phase.append(
                np.log(z["close"][95 : 96 * N : 96] / z["open"][: 96 * N : 96])
            )
            conf[s] = dict(zip(z["time"][: 96 * N], z["close"][: 96 * N]))
    v = pd.Series(np.mean(phase, axis=0))
    state = (v.rolling(28).sum() / np.sqrt((v * v).rolling(28).sum())).shift().values
    for s in S:
        if early:
            files = [month(s, m) for m in months] + list(
                (R / "m19185").glob(f"{s}USDT-15m-2022-??-??.zip")
            )
            b = pd.concat([read(f) for f in files]).set_index("open_time").sort_index()
            rates = pd.concat(
                [read(R / f"m19185/{s}USDT-fundingRate-{m}.zip") for m in months]
            )
            r = dict(zip(rates.calc_time // Q * Q, rates.last_funding_rate))
        else:
            j = json.loads(
                (
                    R / ("m193" if s == "ETH" else "m195transfer") / (s + ".json")
                ).read_bytes()
            )
            b = pd.DataFrame(j["bars"][: N * 96]).set_index("time")
            r = {int(t): k for t, k in j["rates"].items() if int(t) < end}
        assert np.array_equal(b.index, np.arange(start, end, Q)), (
            s,
            len(b),
            b.index[:2],
            b.index[-2:],
            len(b.index.unique()),
        )
        c = pd.Series(b.close.values[95::96])
        h = pd.Series(b.high.values.reshape(-1, 96).max(axis=1))
        ratios.append((c / h.rolling(20).max().shift()).shift().values)
        scores.append(
            ((c - c.rolling(20).mean().shift()) / c.rolling(20).std(ddof=0).shift())
            .shift()
            .values
        )
        p = b.open.values[1::96]
        assert (b.volume.values[1::96] > 0).all()
        f = (
            (b.open * pd.Series(r).reindex(b.index, fill_value=0))
            .cumsum()
            .values[1::96]
        )
        ret.append((np.diff(p) - np.diff(f)) / p[:-1])
        charges.append(1 + p[1:] / p[:-1])
    picks = np.full(N - 1, -1)
    for i in range(28, N - 1):
        a = np.array(ratios)[:, i]
        z = np.array(scores)[:, i]
        if state[i] >= 1 and a.max() > 1:
            picks[i] = a.argmax()
        elif -1 < state[i] < 1 and z.min() < -2:
            picks[i] = z.argmin()
    return (
        days[:-1],
        picks,
        np.array(ret).T,
        np.array(charges).T,
        dict(zip(days, state)),
        conf,
    )


from datetime import datetime, timezone


def algo(e, data):
    days, picks, ret, ch, state, conf = data
    start = days[28]
    end = days[-1] + 2 * D
    raw = json.load(open(R / "m194/ALGO_bars.json"))
    bars = raw["bars"]
    fees = {int(k): v for k, v in raw["rates"].items() if int(k) < end}
    v = np.array([p["volume"] for p in bars if p["time"] < end])
    ok = 1
    for typ in ["perp", "spot"]:
        a = np.load(R / f"m194/ALGO_{typ}.npz")
        ok = (
            ok
            & (a["volume"][: len(v)] > 0)
            & ((2 * a["buy"][: len(v)] > a["volume"][: len(v)]) == (typ == "perp"))
        )
    times = [
        p["time"] + Q
        for i, p in enumerate(bars)
        if start <= p["time"] + Q < end
        and ok[i]
        and p["high"] >= 1.02 * bars[i - 3]["open"]
        and p["close"] < p["open"]
        and p["close"] <= 0.995 * p["high"]
        and v[i] >= 1.5 * np.median(v[i - 96 : i])
    ]
    print("ALGO", len(times))

    def date(t):
        return str(pd.Timestamp(t, unit="ms").date())

    oi = {}
    for dt in {
        date(t + k * M) for t in times for k in (-5, 25, 55, 85, 115, 145, 175, 235)
    }:
        p = R / f"m194ctx/metrics-{dt}.zip"
        if p.exists():
            x = read(p)
            for a in x.itertuples():
                oi[pd.Timestamp(a.create_time).value // 1000000] = float(
                    a.sum_open_interest
                )
    if e:
        earlyz = np.load(R / "m194/ALGO_perp_1m.npz")
        ev, eb, ec = [earlyz[k][:1576800] for k in ("volume", "buy", "close")]
        for coin in ["BTC", "ETH"]:
            conf[coin] = {}
            for m in {
                str(pd.Timestamp(t + k, unit="ms").date())[:7]
                for t in times
                for k in (-Q, 7 * Q)
            }:
                x = read(month(coin, m))
                conf[coin].update(zip(x.open_time, x.close))
    else:
        z = np.load(R / "m193/ALGO_perp.npz")
        cut = sum(z["time"] < end)
        vol, buy, cl = [z[k][:cut] for k in ("volume", "buy", "close")]
    out = []
    for t in times:
        b = json.load(open(R / f"m195/paths/{t}.json"))
        x = b[5]["open"]

        def c(k):
            return b[k - 1]["close"]

        def jump(k):
            return c(k) > max(x, c(k - 30))

        h = 240
        if jump(h) and oi.get(t + 235 * M, 0) > oi.get(t - 5 * M, np.inf):
            h = next((k for k in [300, 360, 420] if c(k) < x or c(k) <= c(k - 30)), 480)

        def fill(k):
            j = next(
                i
                for i in range(k + (5 if t + k * M in times else 1), k + 7)
                if b[i]["volume"] > 0
            )
            y = b[j]["open"]
            f = sum(
                b[i]["open"] * fees[t + i * M]
                for i in range(6, j + 1)
                if (t + i * M) % (32 * Q) == 0
            )
            return (t + j * M, (y - x - f) / x, 1 + y / x)

        base = fill(h)
        part = None
        st = state[t // D * D]
        if st <= -1:
            for k in [60, 120, 180]:
                a = t + k * M
                if (
                    c(k) > x
                    and oi.get(a - 5 * M, np.inf) < oi.get(a - 35 * M, 0)
                    and sum(r["volume"] for r in b[k - 30 : k])
                    < sum(r["volume"] for r in b[k - 60 : k - 30])
                ):
                    i = (a - 1704067200000) // Q
                    j = (a - 1609459200000) // M
                    strong = (
                        (
                            ec[j - 1] > ec[j - 31]
                            and sum(eb[j - 30 : j]) > 0.5 * sum(ev[j - 30 : j])
                        )
                        if e
                        else (
                            cl[i - 1] > cl[i - 3]
                            and sum(buy[i - 2 : i]) > 0.5 * sum(vol[i - 2 : i])
                        )
                    )
                    if not strong:
                        base = fill(k)
                    break
        if (
            st >= 1
            and c(120) > x
            and all(s[t + 7 * Q] > s[t - Q] for s in conf.values())
        ):
            part = fill(120)
        out.append((t + 5 * M, x, base, part))
    return out


from collections import defaultdict


def test(e):
    data = series(e)
    ds, idx, g, c, _, _ = data
    orders = algo(e, data)
    n = 10001
    rng = np.random.Generator(np.random.PCG64(183))
    assignments = np.full((n, len(ds)), -1, dtype=np.int8)
    assignments[0] = idx
    years = pd.to_datetime(ds, unit="ms").year
    for y in sorted(set(years)):
        mask = np.where((years == y) & (np.arange(len(ds)) >= 28))[0]
        assignments[1:, mask] = rng.permuted(np.tile(idx[mask], (n - 1, 1)), axis=1)
    for bp in (7, 14):
        fee = bp / 10000
        events = defaultdict(list)
        for t, x, b, p in orders:
            events[t].append((0, x, b, p))
        for i, t in enumerate(ds):
            if i >= 28:
                events[t + Q].append((1, i))
        for _, _, b, p in orders:
            events[b[0]]
            if p:
                events[p[0]]
        events[ds[-1] + Q + D]
        cash = np.full(n, 1000.0)
        held = np.zeros((2, n))
        sales = defaultdict(list)
        count = 0
        free = 0
        for t in sorted(events):
            for j, res, pnl in sales.pop(t, []):
                cash += pnl
                held[j] -= res
            for j, *v in sorted(events[t]):
                cap = np.minimum(cash, 1000)
                available = np.maximum(
                    0, np.minimum(cap / 2, cap - held.sum(axis=0))
                ) / (1 + fee)
                if j:
                    i = v[0]
                    coins = assignments[:, i]
                    size = np.where(coins < 0, 0.0, available)
                    ret = g[i, coins] - fee * c[i, coins]
                    held[j] = size * (1 + fee)
                    sales[t + D].append((j, held[j].copy(), size * ret))
                else:
                    if t < free:
                        continue
                    x, b, p = v
                    count += 1
                    free = b[0]
                    lots = np.floor(available / x / 10)
                    held[j] = lots * 10 * x * (1 + fee)
                    for leg in ([p, b] if p else [b]):
                        u, r, h = leg
                        qty = lots // 2 if leg is p else lots
                        size = qty * 10 * x
                        sales[u].append((j, size * (1 + fee), size * (r - h * fee)))
                        lots = lots - qty

        net = cash - 1000
        obs = net[0]
        bench = net[1:]
        assert not sales and np.max(np.abs(held)) < 1e-6
        print(
            "early" if e else "OKX",
            bp,
            count,
            (idx >= 0).sum(),
            obs,
            np.quantile(bench, [0.01, 0.5, 0.95, 0.99]),
            sum(bench >= obs),
            (1 + sum(bench >= obs)) / n,
            flush=True,
        )
        assert (
            abs(
                obs
                - {
                    (True, 7): -166.601608,
                    (True, 14): -267.791341,
                    (False, 7): 1420.496677,
                    (False, 14): 1244.430046,
                }[e, bp]
            )
            < 0.00001
        )


print("era bp ALGO_filled rotation_filled net [p01 median p95 p99] count_ge p_plus_one")
for early in (True, False):
    test(early)
