import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import triggers  # noqa: E402


def flat(n, price=100.0, qv=100.0, tb=0.0):
    return [[price, price, price, price, qv, tb] for _ in range(n)]


def squeeze_bars(n=40, at=29):
    bars = flat(n)
    for i in range(15, 30):
        bars[i][4] = 300.0
    for i in range(at - 14, at + 1):
        bars[i][4] = 300.0
    # Bar `at`: starker Anstieg, hoher Taker-Anteil
    bars[at][3] = 105.0
    bars[at][5] = 0.7 * bars[at][4]
    return bars


class TriggerTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(triggers([], 0.05), (None, None))

    def test_partial_basic(self):
        bars = flat(10)
        bars[3][3] = 94.0
        self.assertEqual(triggers(bars, 0.05), (None, 5))

    def test_partial_boundary_inclusive(self):
        bars = flat(10)
        bars[0][0] = 100.0
        bars[2][3] = 100.0 * (1 - 0.05)
        self.assertEqual(triggers(bars, 0.05)[1], 4)

    def test_partial_at_index_zero(self):
        bars = flat(5)
        bars[0][3] = 90.0
        self.assertEqual(triggers(bars, 0.05)[1], 2)

    def test_partial_out_of_range(self):
        bars = flat(5)
        bars[3][3] = 90.0
        self.assertEqual(triggers(bars, 0.05)[1], None)

    def test_squeeze_basic(self):
        self.assertEqual(triggers(squeeze_bars(), 0.5)[0], 31)

    def test_squeeze_not_before_29(self):
        bars = squeeze_bars()
        self.assertEqual(triggers(bars[:30], 0.5)[0], None)  # 29+2 >= 30
        self.assertEqual(triggers(bars[:31], 0.5)[0], None)
        self.assertEqual(triggers(bars[:32], 0.5)[0], 31)

    def test_squeeze_taker_share_threshold(self):
        bars = squeeze_bars()
        bars[29][5] = 0.59 * bars[29][4]
        self.assertEqual(triggers(bars, 0.5)[0], None)
        bars[29][5] = 0.6 * bars[29][4]
        self.assertEqual(triggers(bars, 0.5)[0], 31)

    def test_squeeze_volume_ratio(self):
        bars = squeeze_bars()
        for i in range(0, 15):
            bars[i][4] = 160.0  # prior 2400, recent 4500 -> <2x? 4500/2400<2
        self.assertEqual(triggers(bars, 0.5)[0], None)

    def test_squeeze_zero_prior_volume(self):
        bars = squeeze_bars()
        for i in range(0, 15):
            bars[i][4] = 0.0
        self.assertEqual(triggers(bars, 0.5)[0], None)

    def test_squeeze_momentum_condition(self):
        bars = squeeze_bars()
        bars[24][3] = 140.0  # Close i-5 / Open i-9 groß -> Bedingung verletzt
        self.assertEqual(triggers(bars, 0.5)[0], None)

    def test_independent(self):
        bars = squeeze_bars()
        bars[10][3] = 90.0
        self.assertEqual(triggers(bars, 0.05), (31, 12))


if __name__ == "__main__":
    unittest.main()
