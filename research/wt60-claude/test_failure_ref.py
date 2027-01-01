import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from failure_ref import failure  # noqa: E402


class FailureTest(unittest.TestCase):
    def test_long_return(self):
        self.assertEqual(failure([111, 112, 109], 100, 110, 1), 3)

    def test_short_return(self):
        self.assertEqual(failure([99, 98, 100.5], 100, 110, -1), 3)

    def test_first_index(self):
        self.assertEqual(failure([105, 106], 100, 110, 1), 1)

    def test_boundaries_inclusive(self):
        self.assertEqual(failure([111, 110], 100, 110, 1), 2)
        self.assertEqual(failure([99, 100], 100, 110, -1), 2)

    def test_fourth_candle_counts_fifth_not(self):
        self.assertEqual(failure([111, 112, 113, 110, 105], 100, 110, 1), 4)
        self.assertIsNone(failure([111, 112, 113, 114, 105], 100, 110, 1))

    def test_no_return(self):
        self.assertIsNone(failure([111, 115, 120], 100, 110, 1))

    def test_jump_across_range_is_no_return(self):
        self.assertIsNone(failure([111, 90, 89], 100, 110, 1))
        self.assertIsNone(failure([99, 120, 121], 100, 110, -1))

    def test_empty(self):
        self.assertIsNone(failure([], 100, 110, 1))

    def test_degenerate_range(self):
        self.assertEqual(failure([101, 100], 100, 100, 1), 2)

    def test_nan_close_ignored(self):
        self.assertEqual(failure([float("nan"), 105], 100, 110, 1), 2)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            failure([105], 100, 110, 0)
        with self.assertRaises(ValueError):
            failure([105], 110, 100, 1)

    def test_accepts_iterator_and_does_not_mutate(self):
        data = [111, 105]
        failure(data, 100, 110, 1)
        self.assertEqual(data, [111, 105])
        self.assertEqual(failure(iter([111, 105]), 100, 110, 1), 2)


if __name__ == "__main__":
    unittest.main()
