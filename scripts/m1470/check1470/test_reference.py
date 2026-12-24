import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import blocks  # noqa: E402

NAN, INF = float("nan"), float("inf")


class FirstFilter(unittest.TestCase):
    def test_boundaries(self):
        self.assertTrue(blocks(0.05, 100, 99, 10, 5, 0.1)[0])
        self.assertFalse(blocks(0.0499, 100, 90, 10, 5, 0.1)[0])
        self.assertFalse(blocks(0.10, 100, 99.5, 10, 5, 0.1)[0])
        self.assertTrue(blocks(0.10, 100, 80, 10, 5, 0.1)[0])

    def test_invalid(self):
        self.assertFalse(blocks(None, 100, 90, 10, 5, 0.1)[0])
        self.assertFalse(blocks(NAN, 100, 90, 10, 5, 0.1)[0])
        self.assertFalse(blocks(0.1, INF, 90, 10, 5, 0.1)[0])


class SecondFilter(unittest.TestCase):
    def test_true_and_boundary(self):
        self.assertEqual(blocks(0, 1, 1, 10, 10, 0.01), (False, True))
        self.assertFalse(blocks(0, 1, 1, 10, 11, 0.01)[1])

    def test_funding(self):
        self.assertFalse(blocks(0, 1, 1, 10, 5, 0)[1])
        self.assertFalse(blocks(0, 1, 1, 10, 5, -0.1)[1])
        self.assertFalse(blocks(0, 1, 1, 10, 5, None)[1])
        self.assertFalse(blocks(0, 1, 1, 10, 5, NAN)[1])

    def test_oi_invalid(self):
        for oi5 in (0,-1):
            self.assertFalse(blocks(0, 1, 1, 10, oi5, 0.1)[1])
        for oi65 in (None, NAN, INF, 0, -1):
            self.assertFalse(blocks(0, 1, 1, oi65, 0, 0.1)[1], oi65)
        self.assertFalse(blocks(0, 1, 1, 10, None, 0.1)[1])
        self.assertFalse(blocks(0, 1, 1, 10, NAN, 0.1)[1])

    def test_both(self):
        self.assertEqual(blocks(0.06, 100, 95, 10, 5, 0.1), (True, True))


if __name__ == "__main__":
    unittest.main()
