import unittest
from itertools import permutations

from cascade_ref import cascade


class CascadeTest(unittest.TestCase):
    def test_empty_and_insufficient_events(self):
        self.assertEqual(cascade([]), 0)
        self.assertEqual(cascade([(0, 1), (1, 1), (2, -1), (3, -1)]), 0)

    def test_each_direction_and_unsorted_input(self):
        for side in (1, -1):
            events = [(100, side), (101, side), (159, side), (160, -side)]
            for order in permutations(events):
                with self.subTest(side=side, order=order):
                    self.assertEqual(cascade(order), side)

    def test_duplicates_do_not_count_as_distinct_seconds(self):
        for side in (1, -1):
            self.assertEqual(cascade([(10, side)] * 4 + [(11, side)] * 4), 0)
            self.assertEqual(cascade([(10, side)] * 4 + [(11, side), (12, side)]), side)
        self.assertEqual(cascade([(10, 1), (10, -1), (11, 1), (12, 1)]), 1)

    def test_half_open_boundary_and_rolling_window(self):
        for side in (1, -1):
            self.assertEqual(cascade([(0, side), (1, side), (59, side)]), side)
            self.assertEqual(cascade([(0, side), (1, side), (60, side)]), 0)
            self.assertEqual(cascade([(0, side), (60, side), (61, side), (119, side)]), side)
            self.assertEqual(cascade([(0, side), (60, side), (120, side)]), 0)

    def test_both_sides_qualify_even_at_different_times(self):
        self.assertEqual(cascade([(0, 1), (1, 1), (2, 1),
                                  (100, -1), (101, -1), (102, -1)]), 0)
        self.assertEqual(cascade([(0, 1), (1, 1), (2, 1),
                                  (0, -1), (1, -1), (2, -1)]), 0)


if __name__ == "__main__":
    unittest.main()
