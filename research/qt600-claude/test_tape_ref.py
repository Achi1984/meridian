import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tape_ref import fill  # noqa: E402

ROWS = [(100.0, 1.0), (200.0, 2.0)]


class TapeRef(unittest.TestCase):
    def test_quote_truncates_last(self):
        q, u = fill(ROWS, 200.0, True)
        self.assertAlmostEqual(q, 1.5)
        self.assertAlmostEqual(u, 200.0)

    def test_base_truncates_last(self):
        q, u = fill(ROWS, 2.0, False)
        self.assertAlmostEqual(q, 2.0)
        self.assertAlmostEqual(u, 300.0)

    def test_exact(self):
        self.assertEqual(fill(ROWS, 500.0, True), (3.0, 500.0))

    def test_underfill(self):
        self.assertEqual(fill(ROWS, 1000.0, True), (3.0, 500.0))
        self.assertEqual(fill(ROWS, 10.0, False), (3.0, 500.0))

    def test_empty(self):
        self.assertEqual(fill([], 5.0, True), (0.0, 0.0))

    def test_invalid_target(self):
        for t in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                fill(ROWS, t, True)


if __name__ == "__main__":
    unittest.main()
