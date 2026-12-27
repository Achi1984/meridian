import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from exit114 import exit_index


class ExitIndexTest(unittest.TestCase):
    def test_never_active(self):
        self.assertEqual(exit_index([0.0, 0.009, -0.01, 0.0]), 3)

    def test_single(self):
        self.assertEqual(exit_index([0.02]), 0)

    def test_exit_one_after(self):
        self.assertEqual(exit_index([0.0, 0.01, 0.02, 0.005, 0.03, 0.0]), 4)

    def test_exit_capped_at_last(self):
        self.assertEqual(exit_index([0.01, 0.02, 0.005]), 2)

    def test_activation_bar_itself_not_exit(self):
        self.assertEqual(exit_index([0.01, 0.02, 0.02]), 2)

    def test_low_before_activation_ignored(self):
        self.assertEqual(exit_index([0.0, 0.0, 0.01, 0.006, 0.006, 0.0, 0.0]), 6)

    def test_exit_mid(self):
        self.assertEqual(exit_index([0.01, 0.006, 0.005, 0.0, 0.0, 0.0]), 3)

    def test_invalid(self):
        for bad in ([], [float("nan")], [float("inf")], [0.01, None]):
            with self.assertRaises(ValueError):
                exit_index(bad)


if __name__ == "__main__":
    unittest.main()
