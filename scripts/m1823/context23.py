"""M18.23. Rebuild the pre-entry context in UTC. No trades or outcomes required.

Run from m1823 with the verified local M13.44 and M18 archives.
Columns db, de and lead are differences of simple 24-hour returns, in decimals.
The beta.csv row number is the original pre-exclusion signal ID.
"""
from datetime import datetime
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd


def guard():
    if datetime.now(ZoneInfo("Europe/Vienna")).year >= 2027:
        raise SystemExit("closed")


def read(path, cols):
    guard()
    return pd.read_csv(path, usecols=cols.split(), float_precision="round_trip",
                       parse_dates=["day"] if "day" in cols.split() else None)


def build():
    events = read("../v44/events18.csv", "id c day F age")
    beta = read("../v44/beta.csv", "day c marketflag")
    panel = read("../m1822/panel.csv", "day BTC ETH lead rotation liq size nOI")
    extra = read("../s18/extra.csv", "id h oi funding").query("h == 24")
    assert len(events) == len(extra) == 15127
    assert len(panel) == events.day.nunique() == 1465
    assert len(beta) == 16568 and not beta.duplicated(["day", "c"]).any()
    assert beta.day.max() <= pd.Timestamp("2026-11-24")
    assert events.day.min() >= pd.Timestamp("2021-12-01")
    assert events.day.max() <= pd.Timestamp("2026-11-24")
    assert not events.duplicated(["day", "c"]).any()
    assert events.id.is_unique and events.id.between(0, len(beta)-1).all()
    assert events.loc[events.F.notna(), "age"].between(0, 480).all()
    beta.index.name = "id"
    e = events.merge(beta.reset_index(), on=["id", "day", "c"], validate="1:1")
    e = e.merge(extra, on="id", validate="1:1")
    assert len(e) == len(events) and e.marketflag.isin([0, 1]).all()
    counts = e.groupby("day").agg(size=("id", "size"), nOI=("oi", "count"))
    pd.testing.assert_frame_equal(counts, panel.set_index("day")[["size", "nOI"]].sort_index(),
                                  check_dtype=False)
    guard()
    x = pd.read_pickle("../v44/x")
    assert x.index.max() <= pd.Timestamp("2026-11-30")
    assert x.index.equals(pd.date_range(x.index.min(), x.index.max()))
    assert x.columns.is_unique
    t = x.index.get_indexer(e.day - pd.Timedelta(days=1))
    cols = x.columns.get_indexer(e.c)
    assert (t >= 2).all() and (cols >= 0).all()
    raw = x.to_numpy(dtype=float)
    def returns(idx):
        assert np.min(idx) >= 0
        prices = [raw[t-k, idx] for k in range(3)]
        assert all(np.all(np.isnan(p) | ((p > 0) & np.isfinite(p))) for p in prices)
        return prices[0] / prices[1] - 1, prices[1] / prices[2] - 1
    e["alt24"], e["altprev"] = returns(cols)
    for symbol, name, delta in [("BTCUSDT", "btc", "db"), ("ETHUSDT", "eth", "de")]:
        latest, prior = returns(x.columns.get_loc(symbol))
        e[name] = latest
        e[delta] = latest - prior
    e["lead"] = e.de - e.db
    e = e.merge(panel.rename(columns={"lead": "prior_lead"}), on="day", validate="m:1")
    assert len(e) == len(events)
    for left, right in [("db", "BTC"), ("de", "ETH"), ("lead", "prior_lead")]:
        delta = (e[left] - e[right]).abs()
        assert delta.notna().all() and delta.max() < 1e-12
        assert np.array_equal(np.sign(e[left]), np.sign(e[right]))
        print(left, "maximum absolute error", delta.max(), "sign mismatches 0")
    columns = "id day btc eth db de lead alt24 altprev rotation oi funding F liq marketflag".split()
    out = e[columns].sort_values("id").reset_index(drop=True)
    assert not np.isinf(out.drop(columns="day").to_numpy()).any()
    return out


if __name__ == "__main__":
    data = build()
    guard()
    data.to_csv("context.csv", index=False, date_format="%Y-%m-%d")
    saved = read("context.csv", " ".join(data.columns))
    pd.testing.assert_frame_equal(data, saved, check_exact=True)
    print("Nonmissing rows by period")
    print(saved.groupby(saved.day.dt.year >= 2024).count().T)
    print("Distinct days by feature")
    print(saved.groupby("day").count().gt(0).sum())
