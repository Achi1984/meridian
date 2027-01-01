import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from risk_ref import size  # noqa: E402


def from_returns(rets):
    c = [100.0]
    for r in rets:
        c.append(c[-1] * (1 + r))
    return c


def pstd(xs):
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / len(xs))


class SizeTest(unittest.TestCase):
    def test_constant_is_100(self):
        self.assertEqual(size([5.0] * 49), 100.0)

    def test_cap_at_100(self):
        rets = [0.001, -0.001] * 12 + [0.0005, -0.0005] * 12  # 0.5/sigma > 100, jüngere Hälfte ruhiger
        self.assertEqual(size(from_returns(rets)), 100.0)

    def test_formula_equal_halves(self):
        rets = [0.02, -0.02] * 24
        closes = from_returns(rets)
        r = [closes[i] / closes[i - 1] - 1 for i in range(1, 49)]
        self.assertAlmostEqual(size(closes), 0.5 / pstd(r), places=9)

    def test_halved_when_recent_higher(self):
        rets = [0.01, -0.01] * 12 + [0.03, -0.03] * 12
        closes = from_returns(rets)
        r = [closes[i] / closes[i - 1] - 1 for i in range(1, 49)]
        self.assertAlmostEqual(size(closes), 0.5 / pstd(r) / 2, places=9)

    def test_not_halved_when_recent_lower(self):
        rets = [0.03, -0.03] * 12 + [0.01, -0.01] * 12
        closes = from_returns(rets)
        r = [closes[i] / closes[i - 1] - 1 for i in range(1, 49)]
        self.assertAlmostEqual(size(closes), 0.5 / pstd(r), places=9)

    def test_cap_then_halve(self):
        rets = [0.0001, -0.0001] * 12 + [0.0003, -0.0003] * 12
        self.assertEqual(size(from_returns(rets)), 50.0)

    def test_invalid_input(self):
        for bad in ([1.0] * 48, [1.0] * 50, [1.0] * 48 + [0.0],
                    [1.0] * 48 + [-1.0], [1.0] * 48 + [float("nan")]):
            with self.assertRaises(ValueError):
                size(bad)


if __name__ == "__main__":
    unittest.main()
