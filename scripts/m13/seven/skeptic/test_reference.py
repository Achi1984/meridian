import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import first_trigger  # noqa: E402


def bar(o=100.0, c=100.0, q=10.0):
    return [o, max(o, c), min(o, c), c, q, q / 2]


def flat(n, **kw):
    return [bar(**kw) for _ in range(n)]


class FirstTriggerTest(unittest.TestCase):
    def test_empty_and_short(self):
        self.assertIsNone(first_trigger([]))
        self.assertIsNone(first_trigger(flat(59)))

    def test_flat_no_trigger(self):
        self.assertIsNone(first_trigger(flat(120)))

    def test_trigger_at_60(self):
        bars = flat(60)
        bars[-1] = bar(100, 105, 10)
        for i in range(45, 60):
            bars[i] = bar(100, 100, 30) if i != 59 else bar(100, 105, 30)
        self.assertEqual(first_trigger(bars), 60)

    def test_first_of_several(self):
        bars = flat(70, q=10)
        for i in range(45, 70):
            bars[i] = bar(100, 106, 25)
        n = first_trigger(bars)
        self.assertEqual(n, 60)

    def test_price_below_threshold(self):
        bars = flat(60)
        for i in range(45, 60):
            bars[i] = bar(100, 104.9, 30)
        self.assertIsNone(first_trigger(bars))

    def test_volume_below_factor(self):
        bars = flat(60)
        for i in range(45, 60):
            bars[i] = bar(100, 106, 19.9)
        for i in range(30, 45):
            bars[i] = bar(100, 100, 10)
        self.assertIsNone(first_trigger(bars))

    def test_volume_exactly_double(self):
        bars = flat(60)
        for i in range(45, 60):
            bars[i] = bar(100, 106, 20)
        self.assertEqual(first_trigger(bars), 60)

    def test_previous_volume_zero(self):
        bars = flat(60, q=0.0)
        for i in range(45, 60):
            bars[i] = bar(100, 106, 50)
        self.assertIsNone(first_trigger(bars))

    def test_uses_open_60_minutes_back(self):
        # Open von Bar 1 ist 100, Open von Bar 0 ist 90: bei n=60 zählt Bar 0.
        bars = flat(61)
        bars[0] = bar(90, 90, 10)
        for i in range(45, 61):
            bars[i] = bar(100, 100, 30)
        bars[59] = bar(100, 94.5, 30)  # 94.5/90 = 1.05
        self.assertEqual(first_trigger(bars), 60)

    def test_later_trigger(self):
        bars = flat(80)
        for i in range(65, 80):
            bars[i] = bar(100, 106, 30)
        n = first_trigger(bars)
        self.assertIsNotNone(n)
        self.assertGreater(n, 60)
        self.assertGreaterEqual(bars[n - 1][3] / bars[n - 60][0], 1.05)


if __name__ == "__main__":
    unittest.main()
