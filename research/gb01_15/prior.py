"""From RE121130 checkout at a1f95838161c5674a5586a22ad7ef978381bf58c with frozen signals."""

import sys

sys.path.insert(0, ".")
import experiment121 as e
import pandas as pd, numpy as np

c, o, rate, _ = e.p.load()
raw = pd.read_csv("btc.csv", index_col="time", parse_dates=True).PriceUSD.loc[
    "2013" : e.r.CUT
]
btc = e.r.chain(
    raw,
    pd.read_csv("coinbase.csv", index_col=0, parse_dates=True).CBBTCUSD.loc[
        e.r.CUT : e.r.END
    ],
)
signals = pd.read_csv("signals.csv", parse_dates=["first_open"])
scores = (
    pd.read_csv("scores.csv")
    .query("cost=='base' and lag==1")
    .set_index(["era", "model"])
)
out = []
for era, (start, end) in e.s.ERAS.items():
    dates = c.loc[start:end].index
    plan = {
        dates.get_loc(row[1]): row[2:]
        for row in signals[signals.era == era].itertuples(index=False, name=None)
    }
    calendar = btc.loc[start:end].index
    calendar = calendar[(calendar >= dates[0]) & (calendar <= dates[-1])]
    data = (
        dates,
        dates.get_indexer(calendar),
        o.loc[dates, ["SPY", "QQQ", "GLD"]].values,
        c.loc[dates, ["SPY", "QQQ", "GLD"]].values,
        rate.loc[dates].values,
        rate.reindex(calendar, method="ffill").values,
        btc.loc[calendar].values,
        plan,
    )
    returns = {}
    for model in ["RE103", "RE121", "RE124", "RE126"]:
        eq = e.simulate(data, model, "base", 1)[0]
        np.testing.assert_allclose(
            eq.iloc[-1] - 1000, scores.loc[(era, model), "net"], atol=0.01
        )
        returns[model] = eq.values / np.r_[1000, eq.values[:-1]] - 1
    out.append(pd.DataFrame(returns, index=dates))
pd.concat(out).to_csv("prior.csv")
