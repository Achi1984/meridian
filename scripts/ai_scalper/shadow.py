"""Per-strategy online logistic diagnostic. No order or sizing authority."""

from math import exp, sqrt


def features(e, d):
    bid, ask = (sum(q for _, q in e[k]) for k in ("bids", "asks"))
    volume = e["buy"] + e["sell"]
    flow = (e["buy"] - e["sell"]) / volume if volume else 0
    a, b = e["asks"][0][0], e["bids"][0][0]
    return (
        1.0,
        d * (bid - ask) / (bid + ask),
        d * flow,
        min(1.0, 5000 * (a - b) / (a + b)),
    )


class Shadow:
    def __init__(self):
        self.w = [0.0] * 4
        self.n = 0
        self.loss = 0.0
        self.baseline_loss = 0.0
        self.wins = 0

    def predict(self, x):
        return 1 / (1 + exp(-sum(a * b for a, b in zip(self.w, x))))

    def observe(self, x, p, net):
        # Test before training. Baseline uses only earlier closed trades.
        y = int(net > 0)
        base = (self.wins + 1) / (self.n + 2)
        self.loss += (p - y) ** 2
        self.baseline_loss += (base - y) ** 2
        self.n += 1
        self.wins += y
        for i, v in enumerate(x):
            self.w[i] += 0.25 * (y - p) * v / sqrt(self.n)

    def report(self):
        return {
            "count": self.n,
            "brier": self.loss / self.n if self.n else None,
            "baseline": self.baseline_loss / self.n if self.n else None,
        }
