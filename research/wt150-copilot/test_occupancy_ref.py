"""Tests for inclusive bar occupancy."""

from itertools import product
import unittest

from occupancy_ref import occupied


class OccupiedTests(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([], 0),
            ([(4, 4)], 1),
            ([(8, 10), (1, 3)], 6),
            ([(5, 8), (1, 5), (3, 4), (1, 5)], 8),
            ([(4, 6), (1, 3), (9, 9)], 7),
            ([(-5, -2), (-3, 1)], 7),
            ([(0, 10**18), (10**18, 10**18 + 1)], 10**18 + 2),
        ]
        for intervals, expected in cases:
            with self.subTest(intervals=intervals):
                self.assertEqual(occupied(intervals), expected)

    def test_small_interval_combinations_against_set_union(self):
        intervals = [(start, end) for start in range(-2, 3)
                     for end in range(start, 3)]
        for triple in product(intervals, repeat=3):
            expected = len({bar for start, end in triple
                            for bar in range(start, end + 1)})
            self.assertEqual(occupied(triple), expected, triple)

    def test_iterable_and_input_order_preserved(self):
        intervals = [(5, 6), (1, 2), (3, 4)]
        self.assertEqual(occupied(iter(intervals)), 6)
        self.assertEqual(intervals, [(5, 6), (1, 2), (3, 4)])
