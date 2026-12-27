import unittest
from decimal import Decimal
from enum import IntEnum
from fractions import Fraction
from itertools import permutations

from research.m23181_ref.hours import usage


class UsageTests(unittest.TestCase):
    def test_empty_and_single_interval(self):
        class Time(IntEnum):
            ENTRY = 1
            EXIT = 3_600_001

        self.assertEqual(usage([]), (0, 0))
        self.assertEqual(usage([(1, 3_600_001, 100)]), (100, 100))
        self.assertEqual(usage([(Time.ENTRY, Time.EXIT, 100)]), (100, 100))
        self.assertEqual(usage([(1, 1_800_001, 20)]), (10, 20))

    def test_overlapping_unsorted_and_touching_intervals(self):
        rows = [(3_600_001, 7_200_001, 70), (1, 3_600_001, 100),
                (1_800_001, 5_400_001, 30)]
        self.assertEqual(usage(rows), (200, 130))
        self.assertEqual(usage([(1, 2, 100), (2, 3, 150)])[1], 150)

    def test_against_segment_oracle_in_every_order(self):
        rows = [(1, 4, 10), (1, 4, 20), (2, 3, 7), (4, 6, 40)]
        times = sorted({time for entry, exit_, _ in rows for time in (entry, exit_)})
        segments = [(end - start, sum(amount for entry, exit_, amount in rows
                                      if entry <= start < exit_))
                    for start, end in zip(times, times[1:])]
        expected = (Fraction(sum(duration * amount for duration, amount in segments),
                             3_600_000),
                    max(amount for _, amount in segments))
        for order in permutations(rows):
            self.assertEqual(usage(list(order)), expected)

    def test_exact_small_capital_after_large_position_exits(self):
        rows = [(1, 2, 10**30), (1, 3, 1), (2, 3, 2)]
        self.assertEqual(usage(rows)[0], Fraction(10**30 + 4, 3_600_000))
        self.assertEqual(usage([(1, 2, 10**30), (1, 3, 1),
                                (2, 3, 10**30)])[1], 10**30 + 1)
        self.assertEqual(usage([(1, 3_600_001, Decimal("0.1"))]),
                         (Fraction(1, 10), Fraction(1, 10)))

    def test_invalid_inputs(self):
        for rows in (None, (), [(1, 2)], [[1, 2, 3]], [(1, 2, 3, 4)],
                     [(0, 2, 1)], [(-1, 2, 1)], [(1, 1, 1)], [(2, 1, 1)],
                     [(True, 2, 1)], [(1, False, 1)], [(1.0, 2, 1)],
                     [(1, 2.0, 1)], [(1, 2, 0)], [(1, 2, -1)],
                     [(1, 2, True)], [(1, 2, "1")], [(1, 2, 1j)],
                     [(1, 2, float("nan"))], [(1, 2, float("inf"))],
                     [(1, 2, Decimal("NaN"))], [(1, 2, Decimal("Infinity"))]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                usage(rows)


if __name__ == "__main__":
    unittest.main()
