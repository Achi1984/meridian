"""Independent audit of #2898 RE134. Python, pandas, numpy, pyarrow.
Run with path of the raw input directory as argument. No strategy imports.
Comparator: same accounts, BTC, fees, calendar and yearly rebalancing,
ETF fraction constant at time-mean of effective targets (equal weight per trading day).
"""

import sys
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd

root = Path(sys.argv[1])
end = "2026-11-30"
for f, digest in dict(
    zip(
        ("prices.parquet", "rates.csv", "btc.csv", "coinbase.csv"),
        (
            "d078a56d7b1c36ebe5119023adc65dbce778eabf29304529607d8be417e6b395",
            "ad1fe01f82d2368dd57b164cf0f41d895aa1ae43a2dd789d53507cd5f7b92703",
            "06495ff8e643432e6948b7b4686ce44fc106217287dabdc1b38351d9ddec46c3",
            "1db59e96aeacab5980353c235c3209605dc1e4404b236b3a4640d78302f726da",
        ),
    )
).items():
    with (root / f).open("rb") as data:
        if hashlib.file_digest(data, "sha256").hexdigest() != digest:
            raise ValueError(f)
raw = pd.read_parquet(
    root / "prices.parquet",
    columns=["date", "ticker", "open", "close", "adj_close"],
    filters=[
        ("date", ">=", pd.Timestamp("2013-01-01")),
        ("date", "<=", pd.Timestamp(end)),
        ("ticker", "in", ["SPY", "QQQ", "GLD"]),
    ],
)
panel = raw.set_index(["date", "ticker"]).unstack().sort_index()
close = panel.adj_close
op = panel.open * close / panel.close
r = (
    pd.read_csv(root / "rates.csv", index_col=0, parse_dates=True)
    .iloc[:, 0]
    .loc[:end]
    .dropna()
)
rate = (r.reindex(close.index, method="pad").shift(2) - 0.5).clip(lower=0) / 36500.0
b1 = pd.read_csv(root / "btc.csv", index_col=0, parse_dates=True).PriceUSD.loc[
    "2013":"2026-05-22"
]
b2 = pd.read_csv(root / "coinbase.csv", index_col=0, parse_dates=True).CBBTCUSD.loc[
    "2026-05-22":end
]
btc = pd.concat((b1, (b2 / b2.iloc[0] * b1.iloc[-1]).iloc[1:]))
assert btc.index.equals(pd.date_range("2013-01-01", end)) and btc.gt(0).all()
assert (
    op.gt(0).all().all()
    and close.gt(0).all().all()
    and close.index[-1] == pd.Timestamp(end)
)


def orders(days, delay):
    prev = 4
    times = {}
    for i, day in enumerate(days):
        if i and day.month == days[i - 1].month:
            continue
        spy = close.SPY.loc[:day].iloc[:-1]
        step = 1 + sum(spy.iloc[-1] >= spy.tail(n).mean() for n in (50, 100, 200))
        prev = min(prev + 1, step)
        yest = btc.loc[:day].iloc[:-1]
        times[days[i + delay - 1]] = (
            max(1, prev - 1) / 4,
            50.0 * (yest.iloc[-1] > yest.tail(200).mean()),
            day.month == 1,
        )
    return times


def simulate(days, plan, constant, scale):
    # Dollar market values with separate ETF opening and closing marks.
    budget = 950.0
    sleeve = 50.0
    contracts = np.zeros(3)
    coin = 0.0
    z = 0.001 * scale
    brokerage = 0.35 * scale
    spread = 0.0003 * scale
    equity = [1000.0]
    last_session = days[0]
    target = None
    fund = 950.0
    charges = 0.0
    calendar = btc.loc[days[0] : days[-1]].index
    btc_chg = btc.reindex(calendar).pct_change().fillna(0.0)
    rf = rate.reindex(calendar, method="ffill")
    for day in calendar:
        if day != days[0]:
            sleeve *= 1 + rf.at[day]
            coin *= 1 + btc_chg.at[day]
        if day in days:
            budget *= 1 + rf.at[day] * (day - last_session).days
            last_session = day
            if day in plan:
                q, w, jan = plan[day]
                if constant is not None:
                    q = constant
                if jan or target != q:
                    prices = op.loc[day].to_numpy()
                    pos = prices * contracts
                    before = budget + sum(pos)
                    # Solve for same target dollar value for each asset with bisection.
                    lo, hi = 0.0, before / 3
                    for _ in range(60):
                        amount = (lo + hi) / 2
                        costs = sum(
                            spread * abs(v - amount) + brokerage
                            for v in pos
                            if abs(v - amount) > 1e-8
                        )
                        if amount * 3 > (before - costs) * q:
                            hi = amount
                        else:
                            lo = amount
                    contracts = amount / prices
                    charges += costs
                    budget = before - costs - 3 * amount
                    target = q
                revised = min(w, coin + sleeve / (1 + z))
                fee = abs(revised - coin) * z
                sleeve += coin - revised - fee
                coin = revised
                charges += fee
            funds = close.loc[day].to_numpy() * contracts
            fund = budget + sum(funds)
            if day == days[-1]:
                cost = sum(spread * v + brokerage for v in funds if v > 0)
                fund -= cost
                charges += cost
        ceiling = (fund + sleeve + coin * (1 - z)) / (20 - z)
        sale = max(0.0, coin - min(50.0, ceiling)) if day != days[-1] else coin
        coin -= sale
        sleeve += sale * (1 - z)
        charges += z * sale
        if day in days:
            equity.append(fund + sleeve + coin)
    net = equity[-1] - 1000.0
    growth = 100 * (
        (equity[-1] / 1000.0) ** (365.25 / ((days[-1] - days[0]).days + 1)) - 1
    )
    dd = 100 * max(1 - np.asarray(equity) / np.maximum.accumulate(equity))
    return net, growth, dd, charges


rows = []
for era, a, b in [("early", "2015", "2019"), ("late", "2020", end)]:
    days = close.loc[a:b].index
    for lag in (1, 2):
        plan = orders(days, lag)
        matched = (
            pd.Series({t: v[0] for t, v in plan.items()})
            .reindex(days, method="pad")
            .dropna()
            .mean()
        )
        for scale, cost in [(1, "base"), (2, "stress")]:
            dyn = simulate(days, plan, None, scale)
            fixed = simulate(days, plan, matched, scale)
            rows.append([era, lag, cost, matched, *dyn, *fixed])
results = pd.DataFrame(
    rows,
    columns="era lag cost q net cagr dd fees fixed_net fixed_cagr fixed_dd fixed_fees".split(),
)
print(results.to_string(index=False))
if (root / "scores.csv").exists():
    # Results used only after calculation.
    official = pd.read_csv(root / "scores.csv").query("model=='RE134'")
    join = results.merge(
        official,
        on=["era", "lag", "cost"],
        suffixes=["", "_published"],
        validate="one_to_one",
    )
    assert len(join) == 8
    for metric in ["net", "cagr", "dd", "fees"]:
        np.testing.assert_allclose(
            join[metric], join[metric + "_published"], rtol=0, atol=1.0e-6
        )
    print("All eight RE134 results confirmed.")
