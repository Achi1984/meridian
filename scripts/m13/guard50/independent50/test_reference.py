import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import depth_size, trigger  # noqa: E402


class DepthTest(unittest.TestCase):
    def test_cap_and_rule(self):
        self.assertEqual(depth_size(1000, 1_000_000), 1000)
        self.assertEqual(depth_size(1000, 50_000), 500)

    def test_invalid_or_small(self):
        for d in (None, 0, -1, float("nan"), "x", True):
            self.assertEqual(depth_size(1000, d), 0)
        self.assertEqual(depth_size(None, 1000), 0)
        self.assertEqual(depth_size(1000, 400), 0)
        self.assertEqual(depth_size(1000, 500), 5)


class TriggerTest(unittest.TestCase):
    def test_none(self):
        self.assertEqual(trigger([0, -0.001], None, 10), (None, None))
        self.assertEqual(trigger([], None, 10), (None, None))

    def test_funding(self):
        self.assertEqual(trigger([0, -0.002, -0.005, -0.01], None, 10), (3, "funding"))

    def test_squeeze(self):
        self.assertEqual(trigger([0, 0], 1, 10), (1, "squeeze"))

    def test_first_wins(self):
        self.assertEqual(trigger([0, -0.006], 5, 10), (2, "funding"))
        self.assertEqual(trigger([0, -0.006], 1, 10), (1, "squeeze"))

    def test_tie_funding(self):
        self.assertEqual(trigger([0, -0.006], 2, 10), (2, "funding"))

    def test_end_priority(self):
        self.assertEqual(trigger([0, -0.006], None, 2), (None, None))
        self.assertEqual(trigger([0, -0.006], 3, 3), (2, "funding"))


if __name__ == "__main__":
    unittest.main()
