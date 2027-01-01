import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ttf161 import tempo_returns, tempo_warning  # noqa: E402


def series(c0, c7, c14):
    """15 Schlusskurse: Index 0 = c0, 7 = c7, 14 = c14, dazwischen konstant."""
    return [c0] * 7 + [c7] * 7 + [c14]


class TempoTest(unittest.TestCase):
    def test_warns_positive_but_slower(self):
        self.assertTrue(tempo_warning(series(100, 120, 126)))  # 20 % dann 5 %

    def test_no_warning_when_faster(self):
        self.assertFalse(tempo_warning(series(100, 110, 127)))

    def test_tie_no_warning(self):
        self.assertFalse(tempo_warning(series(100, 110, 121)))  # 10 % und 10 %
        self.assertFalse(tempo_warning([100.0] * 15))

    def test_zero_or_negative_last_no_warning(self):
        self.assertFalse(tempo_warning(series(100, 120, 120)))
        self.assertFalse(tempo_warning(series(100, 120, 110)))

    def test_negative_previous_no_warning(self):
        self.assertFalse(tempo_warning(series(100, 90, 95)))  # letzte > vorige

    def test_returns_values(self):
        last, prev = tempo_returns(series(100, 120, 126))
        self.assertAlmostEqual(last, 0.05)
        self.assertAlmostEqual(prev, 0.2)

    def test_only_last_15_matter(self):
        self.assertTrue(tempo_warning([5, 1e6, 3] + series(100, 120, 126)))

    def test_short_history(self):
        self.assertIsNone(tempo_returns([100.0] * 14))
        self.assertFalse(tempo_warning([100.0] * 14))
        self.assertFalse(tempo_warning([]))
        self.assertTrue(tempo_warning(series(100, 120, 126)))  # genau 15

    def test_invalid_data(self):
        bad = [float("nan"), float("inf"), -math.inf, 0, -1, None, "1", True]
        for b in bad:
            data = series(100, 120, 126)
            data[3] = b
            with self.assertRaises(ValueError, msg=repr(b)):
                tempo_warning(data)
        with self.assertRaises(ValueError):
            tempo_warning("abc")

    def test_invalid_data_in_short_history(self):
        with self.assertRaises(ValueError):
            tempo_warning([100.0, float("nan")])


if __name__ == "__main__":
    unittest.main()
