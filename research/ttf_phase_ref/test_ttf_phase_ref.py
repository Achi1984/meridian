import unittest
from datetime import date, timedelta

import ttf_phase_ref as t


def mk(n, fn, start=date(2021, 1, 3)):
    """fn(symbol, index) -> Kurs."""
    return {s: {start + timedelta(days=k): fn(s, k) for k in range(n)} for s in t.ORDER}


def arrs(closes):
    return t.common_series(closes)[1]


class Weights(unittest.TestCase):
    def test_broad_best_alt(self):
        g = {"BTC": 1.001, "ETH": 1.002, "SOL": 1.004, "XRP": 1.003, "ADA": 1.0005, "BNB": 1.0}
        s = arrs(mk(260, lambda a, k: 100 * g[a] ** k))
        self.assertEqual(t.target_weights(s, 259), {"SOL": 0.5, "BTC": 0.5})

    def test_alt_not_beating_btc_gives_full_btc(self):
        g = {"BTC": 1.01, "ETH": 1.001, "SOL": 1.002, "XRP": 1.003, "ADA": 1.0005, "BNB": 1.0}
        s = arrs(mk(260, lambda a, k: 100 * g[a] ** k))
        self.assertEqual(t.target_weights(s, 259), {"BTC": 1.0})

    def test_tie_goes_to_first_in_order_and_equality_not_above(self):
        g = {"BTC": 1.001, "ETH": 1.003, "SOL": 1.003, "XRP": 1.003, "ADA": 1.003, "BNB": 1.003}
        s = arrs(mk(260, lambda a, k: 100 * g[a] ** k))
        self.assertEqual(set(t.target_weights(s, 259)), {"ETH", "BTC"})
        # Gleichstand mit BTC-Rendite: kein Vorteil -> 100 % BTC
        s2 = arrs(mk(260, lambda a, k: 100 * 1.002 ** k))
        self.assertEqual(t.target_weights(s2, 259), {"BTC": 1.0})

    def test_equal_close_to_sma_is_not_above(self):
        s = arrs(mk(260, lambda a, k: 100.0))
        self.assertEqual(t.target_weights(s, 259), {})

    def test_weak_above200_half_btc(self):
        # BTC steigt, Alts fallen -> nicht breit
        s = arrs(mk(260, lambda a, k: 100 * (1.002 ** k if a == "BTC" else 0.999 ** k)))
        self.assertEqual(t.target_weights(s, 259), {"BTC": 0.5})

    def test_below200_broad_above50_half_btc_else_cash(self):
        def f(a, k):  # lange Hausse, dann Einbruch, dann Erholung über SMA50
            base = 100 + k if k < 200 else 300 - (k - 200) * 8 if k < 230 else 60 + (k - 230) * 3
            return base
        s = arrs(mk(260, f))
        i = 259
        btc = s["BTC"]
        self.assertLessEqual(btc[i], sum(btc[i - 199:i + 1]) / 200)
        self.assertGreater(btc[i], sum(btc[i - 49:i + 1]) / 50)
        self.assertEqual(t.target_weights(s, i), {"BTC": 0.5})
        # BTC unter SMA50, Alts breit darüber -> Cash
        s["BTC"][i] = 50.0
        self.assertEqual(t.target_weights(s, i), {})


class Data(unittest.TestCase):
    def test_too_short(self):
        with self.assertRaises(ValueError):
            t.common_series(mk(199, lambda a, k: 100 + k))
        t.common_series(mk(200, lambda a, k: 100 + k))

    def test_gap_raises(self):
        c = mk(260, lambda a, k: 100 + k)
        del c["ETH"][date(2021, 1, 3) + timedelta(days=100)]
        with self.assertRaises(ValueError):
            t.common_series(c)

    def test_non_positive_and_missing_symbol(self):
        c = mk(260, lambda a, k: 100 + k)
        c["ADA"][date(2021, 1, 10)] = 0.0
        with self.assertRaises(ValueError):
            t.common_series(c)
        c = mk(260, lambda a, k: 100 + k)
        del c["BNB"]
        with self.assertRaises(ValueError):
            t.common_series(c)

    def test_uneven_start_uses_common_days(self):
        c = mk(400, lambda a, k: 100 + k)
        for k in range(50):
            del c["XRP"][date(2021, 1, 3) + timedelta(days=k)]
        days, _ = t.common_series(c)
        self.assertEqual(len(days), 350)


class Backtest(unittest.TestCase):
    def test_hold_and_costs(self):
        c = mk(2200, lambda a, k: 100 * 1.001 ** k, start=date(2021, 1, 3))
        r = t.compare(c)
        self.assertAlmostEqual(r[7]["hold"]["equity"] / r[14]["hold"]["equity"],
                               (1 - 0.0007) / (1 - 0.0014), places=9)
        self.assertGreater(r[7]["strategie"]["equity"], 1.0)
        self.assertGreater(r[7]["hold"]["weeks"], 200)

    def test_flat_market_cash(self):
        r = t.backtest(mk(2200, lambda a, k: 100.0), 7)
        for n in ("strategie", "sma200", "hold"):
            self.assertAlmostEqual(r[n]["equity"], 1.0 if n != "hold" else 0.9993, places=4)


if __name__ == "__main__":
    unittest.main()
