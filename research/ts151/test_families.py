import unittest
import numpy as np
import pandas as pd
from families import signal


def panel(n, columns, freq="D"):
    days = pd.date_range("2020-01-01", periods=n, freq=freq, tz="UTC")
    return pd.DataFrame(100.0, index=days, columns=columns)


class Families(unittest.TestCase):
    def test_pair_and_reversion(self):
        x = panel(61, ["BTC", "ETH"])
        t = x.index[-1]
        self.assertEqual(signal("TS11", x, t).abs().sum(), 0)
        x["ETH"] += np.sin(np.arange(61))
        x.loc[t, "ETH"] = 150
        self.assertEqual(signal("TS11", x, t).to_dict(), {"BTC": .5, "ETH": -.5})
        x["BTC"] += np.cos(np.arange(61))
        for price, direction in [(50, 1), (150, -1), (100, 0)]:
            x.loc[t, "BTC"] = price
            self.assertEqual(signal("TS16", x[["BTC"]], t)["BTC"], direction)

    def test_rotation_and_no_lookahead(self):
        x = panel(128, ["GLD", "QQQ", "SPY"], "B")
        t = x.index[-2]
        self.assertEqual(signal("TS21", x, t).sum(), 0)
        x.loc[t, "GLD"] = 110
        x.iloc[-1] = np.nan
        self.assertEqual(signal("TS21", x, t)["GLD"], 1)

    def test_carry(self):
        x = panel(7, ["BTC_FUNDING"]) * 1e-6
        t = x.index[-1]
        self.assertEqual(signal("TS26", x, t).to_dict(), {"BTC_SPOT": .5, "BTC_PERP": -.5})
        for v in [0, -1]:
            self.assertEqual(signal("TS26", v*x, t).abs().sum(), 0)

    def test_factor_risk_and_order(self):
        x = panel(29, list("ABCDEFGHIJ"))
        t = x.index[-1]
        self.assertEqual(signal("TS31", x, t).abs().sum(), 0)
        x *= np.exp(np.random.default_rng(42).normal(0, .1, x.shape).cumsum(axis=0))
        w = signal("TS31", x, t)
        self.assertAlmostEqual(w.sum(), 0)
        self.assertAlmostEqual((np.log(x).diff() @ w).std()*np.sqrt(365), .10)
        self.assertLess(w.abs().sum(), 1)
        pd.testing.assert_series_equal(w, signal("TS31", x.iloc[:, ::-1], t))

    def test_reject_bad_inputs(self):
        x = panel(22, ["BTC"])
        t = x.index[-1]
        for bad in [x.iloc[:-1], x.drop(x.index[5]), x*0, x*np.inf, x*np.nan,
                    x.iloc[::-1], x.tz_localize(None), x.rename(columns={"BTC": "ETH"}),
                    pd.concat([x, x.tail(1)]), pd.concat([x, x], axis=1)]:
            with self.assertRaises(ValueError):
                signal("TS16", bad, t)


if __name__ == "__main__":
    unittest.main()
