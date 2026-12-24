import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import passes  # noqa: E402


class PassesTest(unittest.TestCase):
    def test_above_median(self):
        self.assertTrue(passes([10, 20, 30, 40, 26]))

    def test_equal_median(self):
        self.assertTrue(passes([10, 20, 30, 40, 25]))

    def test_below_median(self):
        self.assertFalse(passes([10, 20, 30, 40, 24.9]))

    def test_only_d1_to_d4_count(self):
        self.assertFalse(passes([1, 1, 100, 100, 50]))
        self.assertTrue(passes([1, 1, 100, 100, 50.5 + 0.5]))

    def test_invalid_values(self):
        for bad in (None, "5", float("nan"), float("inf"), 0, -1, True):
            self.assertFalse(passes([10, 10, 10, 10, bad]))
            self.assertFalse(passes([bad, 10, 10, 10, 10]))

    def test_wrong_length_or_type(self):
        self.assertFalse(passes([10, 10, 10, 10]))
        self.assertFalse(passes([10] * 6))
        self.assertFalse(passes(None))
        self.assertFalse(passes(5))


if __name__ == "__main__":
    unittest.main()
