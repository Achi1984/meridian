"""Unabhängige Referenz: Zerlegung des Unterschieds früher vs. später Verkauf (Long).

delta() liefert (price_delta, fee_delta, funding_delta) in USDT als Ergebnis
"früherer Verkauf minus späterer Verkauf" derselben Menge q. Positiv = früher besser.
"""
import math
import unittest


def _num(x, name, positive=False, nonneg=False):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        raise ValueError(f"{name} ungültig")
    if positive and x <= 0:
        raise ValueError(f"{name} muss > 0 sein")
    if nonneg and x < 0:
        raise ValueError(f"{name} darf nicht negativ sein")
    return float(x)


def delta(q, early, late, funding, bp):
    q = _num(q, "q", positive=True)
    bp = _num(bp, "bp", nonneg=True)
    t_e, p_e = early
    t_l, p_l = late
    t_e = _num(t_e, "Zeit früh")
    t_l = _num(t_l, "Zeit spät")
    p_e = _num(p_e, "Preis früh", positive=True)
    p_l = _num(p_l, "Preis spät", positive=True)
    if t_e >= t_l:
        raise ValueError("früher Verkauf muss vor dem späten liegen")

    price_delta = q * (p_e - p_l)
    # Verkaufsgebühr je Seite; die Einstiegsgebühr ist in beiden Fällen gleich.
    fee_delta = -q * p_e * bp / 1e4 + q * p_l * bp / 1e4
    # Long zahlt bei positiver Rate; früher Ausstieg spart Zahlungen in (früh, spät],
    # inklusive Exit-Zeitpunkt.
    funding_delta = 0.0
    for ts, mark, rate in funding:
        ts = _num(ts, "Funding-Zeit")
        mark = _num(mark, "Funding-Mark", positive=True)
        rate = _num(rate, "Funding-Rate")
        if t_e < ts <= t_l:
            funding_delta += q * mark * rate
    return (price_delta, fee_delta, funding_delta)


class DeltaTest(unittest.TestCase):
    E = (1000, 100.0)
    L = (2000, 90.0)

    def test_price_sign(self):
        p, _, _ = delta(2, self.E, self.L, [], 0)
        self.assertAlmostEqual(p, 20.0)
        p, _, _ = delta(2, (1000, 90.0), (2000, 100.0), [], 0)
        self.assertAlmostEqual(p, -20.0)

    def test_fee(self):
        _, f, _ = delta(2, self.E, self.L, [], 10)
        self.assertAlmostEqual(f, -2 * 100 * 0.001 + 2 * 90 * 0.001)

    def test_funding_sign_and_bounds(self):
        fund = [(1000, 100, 0.01), (1500, 100, 0.01), (2000, 50, 0.02), (2001, 100, 0.5)]
        _, _, fd = delta(1, self.E, self.L, fund, 0)
        # 1000 (Exit früh) ausgeschlossen, 2000 (Exit spät) eingeschlossen, 2001 ausgeschlossen
        self.assertAlmostEqual(fd, 1.0 + 1.0)
        _, _, fd = delta(1, self.E, self.L, [(1500, 100, -0.01)], 0)
        self.assertAlmostEqual(fd, -1.0)

    def test_no_funding(self):
        self.assertEqual(delta(1, self.E, self.L, [], 0)[2], 0.0)

    def test_invalid(self):
        for e, l in [((2000, 1.0), (1000, 1.0)), ((1000, 1.0), (1000, 1.0))]:
            with self.assertRaises(ValueError):
                delta(1, e, l, [], 0)
        for args in [(0, self.E, self.L, [], 0), (1, self.E, self.L, [], -1),
                     (1, (1000, 0), self.L, [], 0),
                     (1, (float("nan"), 1), self.L, [], 0),
                     (1, self.E, self.L, [(1500, 100, float("inf"))], 0)]:
            with self.assertRaises(ValueError):
                delta(*args)


if __name__ == "__main__":
    unittest.main()
