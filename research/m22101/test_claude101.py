import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from claude101 import group  # noqa: E402


class GroupTest(unittest.TestCase):
    def test_mean_per_key(self):
        rows = [("A", 1, 5, 2.0, 1.0), ("A", 1, 5, 6.0, 2.0), ("A", -1, 5, 1, 4), ("B", 1, 7, -3, 3)]
        self.assertEqual(group(rows), {("A", 1, 5): 2.5, ("A", -1, 5): 0.25, ("B", 1, 7): -1.0})

    def test_equal_weight_not_size_weighted(self):
        r = group([("A", 1, 1, 100, 100), ("A", 1, 1, 0, 1)])
        self.assertEqual(r[("A", 1, 1)], 0.5)

    def test_empty(self):
        self.assertEqual(group([]), {})

    def test_invalid(self):
        ok = ("A", 1, 1, 1.0, 1.0)
        bad = [
            ("A", 0, 1, 1, 1), ("A", 2, 1, 1, 1), ("A", True, 1, 1, 1), ("A", 1.0, 1, 1, 1),
            (1, 1, 1, 1, 1), ("A", 1, 0, 1, 1), ("A", 1, -1, 1, 1), ("A", 1, 1.5, 1, 1),
            ("A", 1, True, 1, 1), ("A", 1, 1, math.nan, 1), ("A", 1, 1, math.inf, 1),
            ("A", 1, 1, "1", 1), ("A", 1, 1, True, 1), ("A", 1, 1, 1, 0), ("A", 1, 1, 1, -1),
            ("A", 1, 1, 1, math.inf), ("A", 1, 1, 1, math.nan), ("A", 1, 1, 1e308, 1e-308),
            ("A", 1, 1, 1), ["A", 1, 1, 1, 1], None,
        ]
        for b in bad:
            with self.subTest(b=b), self.assertRaises(ValueError):
                group([ok, b])
        for b in (None, 5, "abc"):
            with self.assertRaises(ValueError):
                group(b)


if __name__ == "__main__":
    unittest.main()
