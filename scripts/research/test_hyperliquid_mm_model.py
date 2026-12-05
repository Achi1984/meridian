import unittest

from hyperliquid_mm_model import MINUTE, observe, flow_gate, levels


class ModelTest(unittest.TestCase):
    def setUp(self):
        self.now = 1800000000000
        self.book = dict(coin="HYPE", time=self.now, levels=[[dict(px="100", sz="1")],
                                                            [dict(px="101", sz="2")]])
        self.candles = []
        for i in range(21):
            t = self.now-(21-i)*MINUTE
            self.candles.append(dict(t=t, T=t+MINUTE-1, s="HYPE", i="1m", c=str(100+i%2)))
        self.trades = [dict(coin="HYPE", tid=i, side="A" if i%2 else "B",
                            sz="1", px="100", time=self.now-i) for i in range(20)]

    def sample(self):
        return observe("HYPE", self.book, self.trades, self.candles, self.now)

    def test_examples_boundaries_and_cap(self):
        _, scenarios = levels(100, 99.99, 100.01, 9.8, "none")
        self.assertAlmostEqual(scenarios[7]["reservationOffsetBps"], -17.2872)
        self.assertIsNone(scenarios[-1]["bid"])
        self.assertIsNone(scenarios[0]["ask"])
        width, _ = levels(100, 99, 101, 20, "none")
        self.assertAlmostEqual(width, 54.08, delta=0.02)
        self.assertEqual(self.sample()["status"], "observed")

    def test_hysteresis_changes_side_and_releases(self):
        for v, prev, expected in [(-0.74,None,"bid"),(-0.60,"bid","bid"),(-0.59,"bid","none"),
                                  (0.72,"bid","ask"),(0.65,"ask","ask"),(0.65,None,"unknown")]:
            self.assertEqual(flow_gate(v, prev), expected)

    def test_no_incomplete_bar_or_duplicate_trades(self):
        expected = self.sample()
        self.candles.append(dict(t=self.now, c="0"))
        self.trades += [self.trades[1]]
        self.assertEqual(self.sample(), expected)
        self.candles.pop(5)
        self.assertEqual(self.sample()["reason"], "missing_closed_minutes")

    def test_invalid_freshness_or_ambiguous_window(self):
        self.trades.append(dict(self.trades[-1], tid=999))
        self.assertEqual(self.sample()["reason"], "ambiguous_trade_cutoff")
        self.trades.pop()
        self.trades[-1]["time"] -= 2*MINUTE
        self.assertEqual(self.sample()["reason"], "insufficient_fresh_trades")
        self.book["time"] -= 15001
        self.assertEqual(self.sample()["reason"], "stale_or_wrong_book")


if __name__ == "__main__":
    unittest.main()
