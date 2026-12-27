"""Cross-check against agent implementations (optional, PYTHONPATH)."""

from study import *
from refsignal import signal
from refcost import pnl
import claim

claim.START = 150.40
matches = []
for s in claim.matches(0.005):
    a, b, c = claim.simulate(s)
    if round(c[8], 2) == -505.67 and round(c[15], 2) == 2218.54:
        matches.append(s)
assert matches
print("paths", matches)
b = load("BTC", "event")
count = 0
for s in ("BCH", "OP", "ONDO"):
    a = load(s, "event")
    z = signals(a, b.close.diff(15))
    cols = [x.tolist() for x in (a.high, a.low, a.close, a.volume, b.close)]
    for i, t in enumerate(a.index):
        if minute("2026-12-21 01:30") <= t < minute("2026-12-23 01:30"):
            ref = signal(*(x[i - 30 : i + 1] for x in cols))
            assert ref == (
                z.iloc[i] if z.iloc[i] * b.close.diff(15).iloc[i] >= 0 else 0
            )
            count += 1
print("signals", count)
for p in ("history", "event", "top"):
    f = pd.read_csv(p + "_trades.csv")
    ref = [
        pnl(1 / x.price, x.price, x.price * (1 + x.r * x.d), x.d, 0.0008, x.funding)
        for x in f.itertuples()
    ]
    np.testing.assert_allclose(f.net, ref, atol=1e-12)
    print(p, len(ref))
