"""GB16–23. Read-only replay. Time unit is UTC minute from Unix epoch."""

from pathlib import Path
import sys, json
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "gb01_15"))
from study import minute, check, signals, outcome, stats, net

YEARS = (2024, 2025, 2026)


def prices(s, y):
    if y not in YEARS:
        raise ValueError("date lock")
    a = pd.read_csv(f"data/{s}USDT-1m-{y}-11.zip", usecols=[0, 1, 2, 3, 4, 5, 9])
    a.index = a.open_time // 60000
    check(a.index)
    left = minute(f"{y}-11-01")
    if (
        a.index[0] != left
        or a.index[-1] >= left + 43200
        or (a.index.to_series().diff().iloc[1:] != 1).any()
    ):
        raise ValueError("bad calendar " + s)
    if not np.isfinite(a.values).all() or (a.close <= 0).any():
        raise ValueError("bad prices")
    return a


def rates(s, y):
    if y not in YEARS:
        raise ValueError("date lock")
    a = pd.read_csv(f"data/{s}USDT-fundingRate-{y}-11.zip")
    t = a.calc_time.to_numpy() // 60000
    r = a.last_funding_rate.to_numpy()
    check(t)
    if not np.isfinite(r).all() or (np.diff(t) <= 0).any() or (np.diff(t) > 480).any():
        raise ValueError("bad funding " + s)
    return t, r


def make(s, y, turn, btc, eth):
    a = prices(s, y)
    t = a.index.to_numpy()
    ft, fr = rates(s, y)
    if ft[-1] + 480 < t[-1]:
        raise ValueError("missing final funding " + s)
    o, h, l, c, v, buy = [
        a[x].to_numpy()
        for x in ("open", "high", "low", "close", "volume", "taker_buy_volume")
    ]
    b = btc.reindex(a.index)
    z = signals(a, b)
    events = np.flatnonzero(((z == -1) & (b <= 0)).to_numpy()[:-1])
    rows = []
    rev = []
    maker = []

    def record(i, d, price=None):
        if price is None:
            j, r, amb, reason = outcome(o, h, l, c, i, d, False)
            price = o[i]
        else:
            # At the opening print a marketable sell is rejected as post-only.
            # Require strict trade-through. Ignore favorable intrabar extremes before fill.
            if o[i] >= price or h[i] <= price:
                return (t[i], 0.0, 0.0, False, "miss", price)
            if h[i] >= price * 1.015:
                j, r, amb, reason = i, -0.015, False, "stop"
            elif i + 1 == len(t):
                j, r, amb, reason = i, 1 - c[i] / price, False, "end"
            else:
                saved = o[i]
                o[i] = price
                low = l[i]
                l[i] = price
                try:
                    j, r, amb, reason = outcome(o, h, l, c, i, d, False)
                finally:
                    o[i] = saved
                    l[i] = low
        x, y1 = ft.searchsorted([t[i], t[j]], side="right")
        if x == 0:
            raise ValueError("funding before first")
        fund = d * np.dot(fr[x:y1], c[t.searchsorted(ft[x:y1]) - 1] / price)
        return t[j], r, fund, amb, reason, price

    btc15 = b.to_numpy()
    eth15 = eth.reindex(a.index).to_numpy()
    edge = a.low.shift().rolling(15).min().to_numpy()
    for k in events:
        i = k + 1
        if t[i] < ft[0]:
            continue
        coin = c[k] / c[k - 15] - 1
        rank = coin - (btc15[k] + eth15[k]) / 2
        common = (
            s,
            t[k],
            t[i],
            -1,
            turn,
            coin,
            btc15[k],
            eth15[k],
            rank,
            coin < min(btc15[k], eth15[k]),
            v[k - 5 : k].sum() > v[k - 10 : k - 5].sum(),
            buy[k] > 0.5 * v[k],
        )
        rows.append(common + record(i, -1))
        maker.append(common + record(i, -1, c[k]))
        if k + 6 < len(t) and c[k + 5] >= edge[k]:
            rev.append((s, t[k], t[k + 6], 1) + common[4:] + record(k + 6, 1))
    return rows, rev, maker


COLS = "s signal start d turn coin btc eth rank weak accel warn end r funding ambiguous reason price".split()


def build(y):
    if y not in YEARS:
        raise ValueError("locked")
    names = json.loads(Path(f"coins{y}.json").read_text())
    if len(names) != 100:
        raise ValueError("universe")
    b, e = [prices(s, y).close.pct_change(15, fill_method=None) for s in ("BTC", "ETH")]
    result = [[], [], []]
    for name, turn in names.items():
        for dest, part in zip(result, make(name[:-4], y, turn, b, e)):
            dest.extend(part)
    for name, x in zip(["short", "reverse", "maker"], result):
        a = (
            pd.DataFrame(x, columns=COLS)
            .sort_values(["start", "s"])
            .reset_index(drop=True)
        )
        if a[["coin", "btc", "eth"]].isna().any().any():
            raise ValueError("benchmark")
        a.to_pickle(f"{name}{y}.pkl")
        print(y, name, len(a), a.s.nunique(), flush=True)


def pick(a, mode="rank"):
    if mode == "alpha":
        return a.sort_values(["start", "s"]).drop_duplicates("start")
    return a.sort_values(
        ["start", mode, "s"], ascending=[True, mode != "turn", True]
    ).drop_duplicates("start")


def account(f):
    keep = []
    free = -1
    for ix, i, j in zip(f.index, f.start, f.end):
        if i > free:
            keep.append(ix)
            free = j
    return f.loc[keep].copy()


def random_paths(a, y, n=10000):
    """Each path samples only when its own slot becomes free."""
    rng = np.random.default_rng(1819 + y)
    a = a.sort_values(["start", "s"])
    t, first, size = np.unique(a.start, return_index=True, return_counts=True)
    nxt = np.searchsorted(t, a.end.to_numpy(), side="right")
    pnl = net(a).to_numpy()
    pos = np.zeros(n, dtype=int)
    eq = np.ones(n)
    count = np.zeros(n, int)
    while True:
        alive = np.flatnonzero(pos < len(t))
        if not len(alive):
            break
        j = pos[alive]
        sel = first[j] + rng.integers(size[j])
        eq[alive] *= 1 + pnl[sel]
        pos[alive] = nxt[sel]
        count[alive] += 1
    return eq * 1000, count


def maker_result(f):
    f = f[f.reason != "miss"].copy()
    # stats() subtracts 8bp at entry. Equal adjustment to model 2bp passive entry.
    f["funding"] -= 0.0006
    return stats(f)


def evaluate(y):
    if y not in YEARS:
        raise ValueError("locked")
    a, r, m = [pd.read_pickle(f"{s}{y}.pkl") for s in ("short", "reverse", "maker")]
    for df in (a, r, m):
        for col in ("signal", "start", "end"):
            check(df[col])
    selected = pick(a)
    f = account(selected)
    best = net(f).groupby(f.s).sum().idxmax()
    choices = a.groupby("start").size()
    f["choices"] = f.start.map(choices)
    f.assign(net=net(f)).to_csv(f"path{y}.csv", index=False)
    eq, n = random_paths(a, y)
    np.savez_compressed(f"paths{y}", final=eq, trades=n)
    tied = a[a.start.isin(choices[choices > 1].index)].copy()
    tied["net"] = net(tied)
    mean = tied.groupby("start").net.mean()
    delta = pick(tied).set_index("start").net - mean
    deltas = pd.DataFrame(
        {
            key: pick(tied, key).set_index("start").net - mean
            for key in ("rank", "alpha", "turn")
        }
    )
    deltas.groupby(deltas.index // 1440).mean().to_csv(f"days{y}.csv")
    made = account(pick(m))
    made.to_csv(f"maker{y}.csv", index=False)
    out = dict(
        year=y,
        signals=len(a),
        minutes=len(choices),
        tied=len(mean),
        contested=int((f.choices > 1).sum()),
        equal_diff_bp=(deltas.mean() * 10000).to_dict(),
        days_positive=int((delta.groupby(delta.index // 1440).mean() > 0).sum()),
        random=dict(
            n=len(eq),
            q05_med_q95=np.quantile(eq, [0.05, 0.5, 0.95]).tolist(),
            median_trades=float(np.median(n)),
            percentile=float(np.mean(eq < (1 + net(f)).prod() * 1000)),
            profit_share=float(np.mean(eq > 1000)),
        ),
        rank=stats(f),
        alpha=stats(account(pick(a, "alpha"))),
        turn=stats(account(pick(a, "turn"))),
        best=best,
        no_best=stats(account(pick(a[a.s != best]))),
        no5=stats(f, drop=5),
        double=stats(f, 2),
        triple=stats(f, 3),
        weak=stats(account(pick(a[a.weak]))),
        accel=stats(account(pick(a[a.accel]))),
        reverse=stats(account(pick(r))),
        no_warning=stats(account(pick(a[~a.warn]))),
        warning_stop={
            str(k): [len(g), float((g.reason == "stop").mean())]
            for k, g in a.groupby("warn")
        },
        maker=maker_result(made),
        attempts=len(made),
        ambiguous=int(f.ambiguous.sum()),
    )
    Path(f"result{y}.json").write_text(json.dumps(out, indent=2, allow_nan=False))
    print(y, out["rank"], out["alpha"], out["random"], flush=True)


if __name__ == "__main__":
    for year in map(int, sys.argv[1:]):
        build(year)
        evaluate(year)
