import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import sweep  # noqa: E402


class SweepTest(unittest.TestCase):
    def test_single_level_exact(self):
        self.assertEqual(sweep([(0.5, 10)], 10), (0.5, 1))

    def test_partial_first_level(self):
        self.assertEqual(sweep([(0.5, 10), (0.6, 10)], 4), (0.5, 1))

    def test_two_levels(self):
        avg, used = sweep([(0.5, 10), (0.7, 10)], 15)
        self.assertEqual(used, 2)
        self.assertAlmostEqual(avg, (5 + 3.5) / 15)

    def test_exact_boundary_between_levels(self):
        self.assertEqual(sweep([(0.5, 10), (0.7, 10)], 10), (0.5, 1))

    def test_all_levels(self):
        avg, used = sweep([(0.5, 10), (0.7, 10)], 20)
        self.assertEqual(used, 2)
        self.assertAlmostEqual(avg, 0.6)

    def test_insufficient_depth(self):
        self.assertIsNone(sweep([(0.5, 10), (0.7, 10)], 21))

    def test_empty_book(self):
        self.assertIsNone(sweep([], 1))

    def test_twenty_levels(self):
        asks = [(1 + i, 1) for i in range(20)]
        avg, used = sweep(asks, 20)
        self.assertEqual(used, 20)
        self.assertAlmostEqual(avg, 10.5)

    def test_too_many_levels(self):
        with self.assertRaises(ValueError):
            sweep([(1 + i, 1) for i in range(21)], 1)

    def test_invalid_qty(self):
        for q in (0, -1, math.nan, math.inf, True, "1", None):
            with self.assertRaises(ValueError, msg=repr(q)):
                sweep([(1, 1)], q)

    def test_invalid_levels(self):
        bad = [
            [(0, 1)], [(-1, 1)], [(1, 0)], [(1, -1)],
            [(math.nan, 1)], [(1, math.inf)], [(math.inf, 1)],
            [(1, 1, 1)], [1], [("1", 1)], [(True, 1)],
        ]
        for asks in bad:
            with self.assertRaises(ValueError, msg=repr(asks)):
                sweep(asks, 1)

    def test_not_strictly_ascending(self):
        for asks in ([(1, 1), (1, 1)], [(2, 1), (1, 1)]):
            with self.assertRaises(ValueError):
                sweep(asks, 1)

    def test_invalid_even_if_not_reached(self):
        with self.assertRaises(ValueError):
            sweep([(1, 5), (0.5, 5)], 1)

    def test_asks_not_iterable(self):
        with self.assertRaises(ValueError):
            sweep(None, 1)


if __name__ == "__main__":
    unittest.main()
