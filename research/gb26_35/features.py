"""GB26–33. Only completed candles enter a decision."""

from prepare import MONTHS
from pathlib import Path
import numpy as np, pandas as pd, sys, json

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "gb01_15"))
from study import minute, check, signals

ROOT = Path("data")


def window(p):
    if p == "trio":
        return MONTHS, ["BCH", "ONDO", "OP"]
    if p not in ("2024", "2025", "2026"):
        raise ValueError("locked period")
    names = json.loads(Path("coins" + p + ".json").read_text())
    if len(names) != 100:
        raise ValueError("universe")
    return [p + "-11"], sorted(s[:-4] for s in names)


def read(s, months, kind="1m"):
    if not months or any(m not in MONTHS for m in months):
        raise ValueError("locked")
    return pd.concat(
        [
            pd.read_csv(
                ROOT / f"{s}USDT-{kind}-{m}.zip",
                usecols=[0, 1, 2, 3, 4, 5, 9] if kind == "1m" else None,
            )
            for m in months
        ],
        ignore_index=True,
    )


def prices(s, months):
    a = read(s, months)
    a.index = a.open_time // 60000
    check(a.index)
    end = (
        minute(months[-1] + "-01")
        + pd.Timestamp(months[-1] + "-01").days_in_month * 1440
    )
    if not np.array_equal(a.index, np.arange(minute(months[0] + "-01"), end)):
        raise ValueError("incomplete " + s)
    if not np.isfinite(a.values).all() or a.low.min() <= 0:
        raise ValueError("price " + s)
    return a


def funding(s, months, t):
    f = read(s, months, "fundingRate")
    ft = f.calc_time.to_numpy() // 60000
    check(ft)
    r = f.last_funding_rate.to_numpy()
    if (
        not np.isfinite(r).all()
        or (np.diff(ft) <= 0).any()
        or (np.diff(ft) > 480).any()
        or ft[-1] + 480 < t[-1]
        or ft[0] > t[0] + 480
    ):
        raise ValueError("funding " + s)
    return ft - t[0], r


def definitions(a, b):
    v = a.volume.rolling(5).sum()
    buy = a.taker_buy_volume.rolling(5).sum()
    lo = a.low.shift().rolling(15).min()
    hi = a.high.shift().rolling(15).max()
    c = a.close
    early = (
        (hi > lo)
        & (c >= lo)
        & (c <= lo + 0.25 * (hi - lo))
        & (c < c.shift(5))
        & (v > 0)
        & (buy < v * 0.5)
        & (b <= 0)
    )
    base = (signals(a, b) == -1) & (b <= 0)
    cont = (
        (a.high > a.low)
        & (c >= a.low)
        & (c <= a.low + 0.25 * (a.high - a.low))
        & (a.volume > 0)
        & (a.taker_buy_volume < 0.5 * a.volume)
    )
    # Index is the current decision minute, five bars after the breakout.
    bounce = base.shift(5, fill_value=False) & (c > c.shift(5)) & (c < lo.shift(5))
    return base, early, bounce, cont, lo


def diagnostics(e, z, n):
    # Future outcomes used only for scoring, never sent to account selection.
    out = []
    for h in (1, 5, 15):
        eligible = e[e + h < n - 1]
        hits = z[z >= 15 + h]
        out.extend(
            [
                len(eligible),
                int(
                    (
                        np.searchsorted(z, eligible + h, "right")
                        > np.searchsorted(z, eligible, "right")
                    ).sum()
                ),
                len(hits),
                int((np.searchsorted(e, hits) > np.searchsorted(e, hits - h)).sum()),
            ]
        )
    return out


def panel(p):
    months, names = window(p)
    b = prices("BTC", months).close.pct_change(15, fill_method=None)
    eth = prices("ETH", months).close.pct_change(15, fill_method=None)
    t = b.index.to_numpy()
    down = np.zeros(len(t), int)
    cache = {}
    panels = []
    diag = []
    for s in names:
        a = prices(s, months)
        ft, fr = funding(s, months, t)
        c = a.close
        ret = c.pct_change(15, fill_method=None)
        down += (ret < 0).to_numpy()
        base, early, bounce, cont, lo = definitions(a, b)
        active = np.arange(len(t)) >= ft[0] - 1
        active[-1] = False
        early &= active
        base &= active
        bounce &= active
        k = np.flatnonzero(base | early | bounce)
        old = np.where(bounce.to_numpy()[k], k - 5, k)
        rank = (ret - (b + eth) / 2).to_numpy()
        df = pd.DataFrame(
            dict(
                s=s,
                k=k,
                rank=rank[k],
                oldrank=rank[old],
                base=base.to_numpy()[k],
                early=early.to_numpy()[k],
                bounce=bounce.to_numpy()[k],
                cont=cont.to_numpy()[k],
                leader=((b.shift() < 0) & (eth.shift() < 0)).to_numpy()[k],
                limit=lo.to_numpy()[old],
            )
        )
        panels.append(df)
        diag.append(diagnostics(np.flatnonzero(early), np.flatnonzero(base), len(t)))
        buyers = (a.taker_buy_volume > 0.5 * a.volume).to_numpy()
        reversal = np.flatnonzero(buyers[1:] & buyers[:-1]) + 1
        cache[s] = tuple(
            a[x].to_numpy(copy=True) for x in ("open", "high", "low", "close")
        ) + (ft, fr, reversal)
    f = pd.concat(panels, ignore_index=True)
    k = f.k.to_numpy()
    f["breadth"] = (down[k] > 0.5 * len(names)) & (down[k] > down[k - 5])
    return t, cache, f, np.sum(diag, axis=0).reshape(3, 4)
