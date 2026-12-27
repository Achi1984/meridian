"""Cross-check GB18 ledgers, costs and decision functions."""

from features import *
from ref26 import early
from ref28 import continuation
from ref27 import bounce
from refcost import pnl


def verify(p):
    months, names = window(p)
    b = prices("BTC", months).close.pct_change(15, fill_method=None)
    counts = np.zeros(3, int)
    pending = []
    for s in names:
        a = prices(s, months)
        z, e, r, q, lo = definitions(a, b)
        hi = a.high.shift().rolling(15).max()
        v = a.volume.rolling(5).sum()
        t = a.taker_buy_volume.rolling(5).sum()
        # all early alerts and deterministic negative controls
        k = np.unique(np.r_[np.flatnonzero(e), np.arange(30, len(a), 60)])

        def cols(*args):
            return zip(*(u.to_numpy()[k].tolist() for u in args))

        ref = [early(*x) for x in cols(lo, hi, a.close, a.close.shift(5), v, t, b)]
        assert np.array_equal(ref, e.to_numpy()[k])
        counts[0] += len(k)
        k = np.flatnonzero(z)
        ref = [
            continuation(*x)
            for x in cols(a.low, a.high, a.close, a.volume, a.taker_buy_volume)
        ]
        assert np.array_equal(ref, q.to_numpy()[k])
        counts[1] += len(k)
        k = k[k + 5 < len(a)]
        pending.append(
            (list(cols(lo, a.close, a.close.shift(-5))), r.to_numpy()[k + 5])
        )
        counts[2] += len(k)
    f = pd.read_csv(f"ledger_{p}.csv", float_precision="round_trip")
    check(f.start)
    check(f.end)
    ref = [
        pnl(1 / x.price, x.price, x.price * (1 - x.r), -1, 0.0008, x.funding)
        + 0.0006 * (x.rule == "GB32")
        for x in f.itertuples()
    ]
    np.testing.assert_allclose(ref, f.net, atol=1e-12)
    for _, g in f.groupby("rule"):
        assert np.all(g.start.to_numpy()[1:] > g.end.to_numpy()[:-1])
    if p != "trio":
        prior = pd.read_csv(f"path{p}.csv")
        new = f.query("rule=='GB18'")
        for col in ["start", "end", "s"]:
            assert np.array_equal(prior[col], new[col])
        np.testing.assert_allclose(prior.net, new.net, atol=1e-12)
    print(p, *counts, len(f), flush=True)
    return pending


if __name__ == "__main__":
    items = [x for p in sys.argv[1:] for x in verify(p)]
    for args, expected in items:
        assert np.array_equal([bounce(*x) for x in args], expected)
    print("All checks passed")
