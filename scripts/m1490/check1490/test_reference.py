import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import stop  # noqa: E402


class StopTest(unittest.TestCase):
    def test_long_touch(self):
        bars = [(100, 101, 95, 98), (98, 99, 90, 91)]
        self.assertEqual(stop(100, 1, bars), (1, 90.0))

    def test_long_gap(self):
        bars = [(100, 101, 99, 100), (85, 88, 84, 86)]
        self.assertEqual(stop(100, 1, bars), (1, 85))

    def test_short_touch(self):
        bars = [(100, 105, 99, 104), (104, 110, 103, 109)]
        self.assertEqual(stop(100, -1, bars), (1, 110.0))

    def test_short_gap(self):
        bars = [(115, 120, 114, 118)]
        self.assertEqual(stop(100, -1, bars), (0, 115))

    def test_none(self):
        self.assertIsNone(stop(100, 1, [(100, 105, 91, 100)]))
        self.assertIsNone(stop(100, -1, [(100, 109, 95, 100)]))
        self.assertIsNone(stop(100, 1, []))

    def test_first_touch_only(self):
        bars = [(100, 100, 89, 90), (90, 90, 50, 60)]
        self.assertEqual(stop(100, 1, bars)[0], 0)

    def test_bad_side(self):
        with self.assertRaises(ValueError):
            stop(100, 0, [])


if __name__ == "__main__":
    unittest.main()
