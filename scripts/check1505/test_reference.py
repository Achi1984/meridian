import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import sell  # noqa: E402


class SellTest(unittest.TestCase):
    BIDS = [(100.0, 1.0), (99.0, 2.0), (98.0, 5.0)]

    def test_first_level_only(self):
        self.assertEqual(sell(self.BIDS, 0.5), 100.0)

    def test_exact_first_level(self):
        self.assertEqual(sell(self.BIDS, 1.0), 100.0)

    def test_partial_fills(self):
        # 1 @ 100 + 2 @ 99 + 1 @ 98 = 396 / 4
        self.assertAlmostEqual(sell(self.BIDS, 4.0), 99.0)

    def test_exact_depth(self):
        # 100 + 198 + 490 = 788 / 8
        self.assertAlmostEqual(sell(self.BIDS, 8.0), 98.5)

    def test_insufficient_depth(self):
        self.assertIsNone(sell(self.BIDS, 8.01))

    def test_empty_book(self):
        self.assertIsNone(sell([], 1.0))

    def test_invalid_quantity(self):
        with self.assertRaises(ValueError):
            sell(self.BIDS, 0)


if __name__ == "__main__":
    unittest.main()
