import os
import sys
import unittest
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sales_ref import sales


class SalesTest(unittest.TestCase):
    def test_window_bounds(self):
        rows = [(999, "1", "1", True), (1000, "1", "1", True),
                (59999, "1", "1", True), (60000, "1", "1", True)]
        self.assertEqual(sales(rows, 0, "10"), Decimal(2))

    def test_offset_start(self):
        rows = [(5999, "2", "1", True), (6000, "2", "1", True), (65000, "2", "1", True)]
        self.assertEqual(sales(rows, 5000, "10"), Decimal(2))

    def test_limit_strict(self):
        rows = [(2000, "10", "1", True), (2000, "9.99", "1", True)]
        self.assertEqual(sales(rows, 0, "10"), Decimal("9.99"))

    def test_only_aggressive_sells(self):
        rows = [(2000, "1", "1", False), (2000, "1", "2", True)]
        self.assertEqual(sales(rows, 0, "10"), Decimal(2))

    def test_decimal_exact(self):
        rows = [(2000, "0.1", "0.3", True), (3000, "0.2", "0.1", True)]
        self.assertEqual(sales(rows, 0, "1"), Decimal("0.05"))

    def test_empty(self):
        self.assertEqual(sales([], 0, "1"), Decimal(0))


if __name__ == "__main__":
    unittest.main()
