import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from claude11 import ratio


def series(step=0.01):
    p = [100.0]
    for i in range(20):
        p.append(p[-1] * (1 + step if i % 2 == 0 else 1 / (1 + step)))
    return p


class RatioTest(unittest.TestCase):
    def test_flat(self):
        self.assertEqual(ratio([5] * 21, True, 1), 0.0)

    def test_btc(self):
        p = [100 * 1.01 ** i for i in range(21)]
        self.assertAlmostEqual(ratio(p, True, 1), 0.01 / 0.002)
        self.assertAlmostEqual(ratio(p, True, 2), 0.01 / 0.004)

    def test_other(self):
        p = [100 * 1.01 ** i for i in range(21)]
        self.assertAlmostEqual(ratio(p, False, 1), 0.01 / (2 * 0.0017))
        self.assertAlmostEqual(ratio(p, False, 2), 0.01 / (4 * 0.0017))

    def test_absolute(self):
        p = series()
        down = [100 * 0.99 ** i for i in range(21)]
        self.assertAlmostEqual(ratio(down, True, 1), 0.01 / 0.002)
        self.assertGreater(ratio(p, True, 1), 0)

    def test_invalid(self):
        ok = [1.0] * 21
        bad = [
            (ok[:20], True, 1), (ok + [1.0], True, 1),
            ([0.0] + ok[1:], True, 1), ([-1.0] + ok[1:], True, 1),
            ([math.nan] + ok[1:], True, 1), ([math.inf] + ok[1:], True, 1),
            (["1"] + ok[1:], True, 1), ([True] + ok[1:], True, 1),
            ([None] + ok[1:], True, 1),
            (ok, 1, 1), (ok, True, 3), (ok, True, 0), (ok, True, True),
            (ok, True, 1.0), (5, True, 1),
        ]
        for args in bad:
            with self.assertRaises(ValueError, msg=repr(args)[:60]):
                ratio(*args)


if __name__ == "__main__":
    unittest.main()
