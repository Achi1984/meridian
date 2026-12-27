"""Exploratory benchmark for GB26 only. Never used by the selector."""

from features import *

months, names = window("trio")
b = prices("BTC", months).close.pct_change(15, fill_method=None)
rows = []
for s in names:
    a = prices(s, months)
    base, early, *_ = definitions(a, b)
    # First 30 bars dropped for comparable trailing volume, including from alerts.
    available = (np.arange(len(a)) >= 30) & (b <= 0) & ~base
    z = np.flatnonzero(base.to_numpy()[:-1])
    for label, q in [("alert", early), ("other", ~early)]:
        e = np.flatnonzero(available & q)
        for h, (n, hit, _, _) in zip(
            [1, 5, 15], np.array(diagnostics(e, z, len(a))).reshape(3, 4)
        ):
            rows.append((s, label, h, n, hit, hit / n))
f = pd.DataFrame(
    rows, columns=["symbol", "group", "minutes", "eligible", "hits", "fraction"]
)
f.to_csv("context26.csv", index=False)
a = f.groupby(["group", "minutes"])[["eligible", "hits"]].sum()
print(a.hits / a.eligible)
