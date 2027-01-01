import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lock_ref import hit


class LockRefTest(unittest.TestCase):
    def test_long_touch(self):
        self.assertAlmostEqual(hit(1, 100, 0.01, 105, 106, 100.5), 101)
        self.assertAlmostEqual(hit(1, 100, 0, 103, 104, 99), 100)

    def test_long_gap_worse_open(self):
        self.assertEqual(hit(1, 100, 0.01, 99, 102, 98), 99)
        self.assertEqual(hit(1, 100, 0, 100, 101, 99), 100)

    def test_long_not_touched(self):
        self.assertIsNone(hit(1, 100, 0.01, 105, 106, 101.5))
        self.assertIsNone(hit(1, 100, 0, 101, 102, 100.5))

    def test_short_touch(self):
        self.assertAlmostEqual(hit(-1, 100, 0.01, 95, 99.5, 94), 99)
        self.assertAlmostEqual(hit(-1, 100, 0, 97, 101, 96), 100)

    def test_short_gap_worse_open(self):
        self.assertEqual(hit(-1, 100, 0.01, 101, 102, 98), 101)
        self.assertEqual(hit(-1, 100, 0, 100, 101, 99), 100)

    def test_short_not_touched(self):
        self.assertIsNone(hit(-1, 100, 0.01, 95, 98.9, 94))

    def test_no_target_check(self):
        self.assertIsNone(hit(1, 100, 0.01, 105, 200, 150))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            hit(0, 100, 0, 100, 100, 100)
        with self.assertRaises(ValueError):
            hit(1, 100, 0.02, 100, 100, 100)


if __name__ == "__main__":
    unittest.main()
