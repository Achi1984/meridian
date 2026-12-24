import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from reference import trail  # noqa: E402


def flat(price=100.0, rng=1.0):
    return [(price, price + rng / 2, price - rng / 2, price)] * 120


def bar(o, rng=2.0):
    return (o, o + rng / 2, o - rng / 2, o)


class TrailTest(unittest.TestCase):
    def test_never_armed(self):
        self.assertEqual(trail(flat(), 1), 120)
        self.assertEqual(trail(flat(), -1), 120)

    def test_long_exit(self):
        bars = [bar(100.0)] * 120
        bars[20] = bar(110.0)  # arm: 110 >= 110, ATR über Bars 6..19 = 2
        bars[21] = bar(100.0)  # unter Linie
        self.assertEqual(trail(bars, 1), 22)

    def test_short_exit(self):
        bars = [bar(100.0)] * 120
        bars[20] = bar(90.0)
        bars[21] = bar(100.0)  # über Linie
        self.assertEqual(trail(bars, -1), 22)

    def test_not_armed_below_ten_percent(self):
        bars = [bar(100.0)] * 120
        bars[20] = bar(109.9)
        bars[21] = bar(90.0)
        self.assertEqual(trail(bars, 1), 120)

    def test_line_only_tightens(self):
        bars = [bar(100.0)] * 120
        bars[20] = bar(120.0)  # Linie 116; ab h=21 wäre ATR-Linie ca. 113
        bars[21] = bar(115.0)  # nur mit nicht gelockerter Linie ein Exit
        self.assertEqual(trail(bars, 1), 22)

    def test_no_exit_before_bar_14(self):
        bars = [bar(100.0)] * 120
        bars[5] = bar(120.0)
        bars[6] = bar(50.0)
        bars[13] = bar(50.0)
        # best Open bleibt 120, Linie ab h=14 aktiv, Open 100 <= 120-2*ATR
        self.assertGreaterEqual(trail(bars, 1), 15)

    def test_last_checked_bar_is_118(self):
        bars = [bar(100.0)] * 120
        for i in range(20, 119):
            bars[i] = bar(120.0 + 0.01 * i)
        bars[119] = bar(1.0)
        self.assertEqual(trail(bars, 1), 120)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            trail(flat()[:10], 1)
        with self.assertRaises(ValueError):
            trail(flat(), 0)


if __name__ == "__main__":
    unittest.main()
