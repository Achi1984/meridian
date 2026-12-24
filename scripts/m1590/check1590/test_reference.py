import unittest

from .reference import auc, extend_short, runner_signal


def bars(n=120, o=90.0, h=95.0):
    return [(o, h, o - 1, o) for _ in range(n)]


class ExtendShort(unittest.TestCase):
    def test_expiry(self):
        self.assertEqual(extend_short(100, bars(), 88.0), (240, 88.0, "expiry"))

    def test_breakeven_first_hit(self):
        b = bars()
        b[5] = (98.0, 100.0, 97.0, 99.0)
        b[7] = (110.0, 120.0, 100.0, 101.0)
        self.assertEqual(extend_short(100, b, 88.0), (125, 100, "breakeven"))

    def test_gap_up_fills_at_open(self):
        b = bars()
        b[119] = (105.0, 106.0, 104.0, 105.0)
        self.assertEqual(extend_short(100, b, 88.0), (239, 105.0, "breakeven"))

    def test_dict_bars(self):
        b = [{"open": 90, "high": 95, "low": 89, "close": 90}] * 120
        self.assertEqual(extend_short(100, b, 1.0)[2], "expiry")


class Runner(unittest.TestCase):
    def setUp(self):
        self.o = [10.0] * 20 + [11.0]
        self.v = [100.0] * 20 + [300.0]

    def test_true(self):
        self.assertTrue(runner_signal(self.o, self.v))

    def test_open_equal_max_false(self):
        self.o[-1] = 10.0
        self.assertFalse(runner_signal(self.o, self.v))

    def test_volume_below_triple(self):
        self.v[-1] = 299.9
        self.assertFalse(runner_signal(self.o, self.v))

    def test_median_even(self):
        v = [100.0] * 10 + [200.0] * 10 + [300.0]
        self.assertFalse(runner_signal(self.o, v))  # Median 150 -> 450 nötig
        v[-1] = 450.0
        self.assertTrue(runner_signal(self.o, v))

    def test_invalid(self):
        for bad in (None, float("nan"), float("inf"), 0, -1, "x", True):
            o = list(self.o); o[3] = bad
            self.assertFalse(runner_signal(o, self.v))
            v = list(self.v); v[3] = bad
            self.assertFalse(runner_signal(self.o, v))
        self.assertFalse(runner_signal(self.o[:-1], self.v))
        self.assertFalse(runner_signal(self.o, self.v[:-1]))
        self.assertFalse(runner_signal(None, None))


class Auc(unittest.TestCase):
    def test_perfect_and_inverse(self):
        self.assertEqual(auc([1, 2, 3, 4], [0, 0, 1, 1]), 1.0)
        self.assertEqual(auc([4, 3, 2, 1], [0, 0, 1, 1]), 0.0)

    def test_ties(self):
        self.assertEqual(auc([1, 1, 1, 1], [0, 1, 0, 1]), 0.5)
        self.assertAlmostEqual(auc([1, 2, 2, 3], [0, 0, 1, 1]), 0.875)

    def test_missing_class(self):
        self.assertIsNone(auc([1, 2], [1, 1]))
        self.assertIsNone(auc([1, 2], [0, 0]))
        self.assertIsNone(auc([], []))

    def test_bool_labels_unsorted(self):
        self.assertEqual(auc([3, 1, 4, 2], [True, False, True, False]), 1.0)

    def test_length_mismatch(self):
        with self.assertRaises(ValueError):
            auc([1], [0, 1])


if __name__ == "__main__":
    unittest.main()
