import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import triggers  # noqa: E402


def flat(n, price=100.0, qv=100.0, tb=50.0):
    return [[price, price, price, price, qv, tb] for _ in range(n)]


def squeeze_bars(n=40, i=29, taker_share=0.7):
    """Flach, dann ab i-14 Anstieg und doppeltes Volumen."""
    bars = flat(n)
    for k in range(i - 14, n):
        bars[k][4] = 300.0
        bars[k][5] = 300.0 * taker_share
    for k in range(i - 4, i + 1):  # Anstieg in den letzten 5 Bars
        p = 100 + (k - (i - 5)) * 2
        bars[k][0] = bars[k][3] = p
    bars[i][3] = 110.0
    return bars


class Squeeze(unittest.TestCase):
    def test_trigger_execution_i_plus_2(self):
        self.assertEqual(triggers(squeeze_bars(), 0.5)[0], 31)

    def test_taker_share_is_window_sum_not_last_bar(self):
        b = squeeze_bars(taker_share=0.7)
        b[29][5] = 0.0  # letzter Bar allein 0 %, Fenster ~ 67 %
        self.assertEqual(triggers(b, 0.5)[0], 31)
        b = squeeze_bars(taker_share=0.5)
        b[29][5] = b[29][4]  # letzter Bar 100 %, Fenster < 60 %
        self.assertIsNone(triggers(b, 0.5)[0])

    def test_taker_boundary_exactly_60(self):
        self.assertEqual(triggers(squeeze_bars(taker_share=0.6), 0.5)[0], 31)

    def test_volume_ratio_below_two(self):
        b = squeeze_bars()
        for k in range(15, 30):
            b[k][4] = 190.0
            b[k][5] = 190.0
        self.assertIsNone(triggers(b, 0.5)[0])

    def test_zero_volume_not_positive(self):
        b = flat(40, qv=0.0, tb=0.0)
        self.assertIsNone(triggers(b, 0.5)[0])

    def test_close_threshold(self):
        b = squeeze_bars()
        b[29][3] = 102.9
        self.assertIsNone(triggers(b, 0.5)[0])

    def test_too_short_and_last_bar_unexecutable(self):
        self.assertIsNone(triggers(squeeze_bars(n=29, i=28), 0.5)[0])
        self.assertIsNone(triggers(squeeze_bars(n=30, i=29), 0.5)[0])  # 31 >= 30
        self.assertEqual(triggers(squeeze_bars(n=32, i=29), 0.5)[0], 31)

    def test_empty(self):
        self.assertEqual(triggers([], 0.1), (None, None))


class Partial(unittest.TestCase):
    def test_hit(self):
        b = flat(10)
        b[3][3] = 90.0
        self.assertEqual(triggers(b, 0.1)[1], 5)

    def test_boundary_inclusive(self):
        b = flat(10)
        b[0][3] = 90.0
        self.assertEqual(triggers(b, 0.1)[1], 2)

    def test_not_executable(self):
        b = flat(10)
        b[8][3] = 80.0
        self.assertIsNone(triggers(b, 0.1)[1])

    def test_independent_of_squeeze(self):
        s, p = triggers(squeeze_bars(), 0.5)
        self.assertEqual((s, p), (31, None))


if __name__ == "__main__":
    unittest.main()
