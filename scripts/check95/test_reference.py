import math
import os
import sys
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import choose  # noqa: E402


class ChooseTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(choose([]), set())

    def test_overlap_earliest_wins(self):
        rows = [(1, "BTC", "Binance", 0, 10, 1), (2, "BTC", "Binance", 5, 15, 99)]
        self.assertEqual(choose(rows), {1})

    def test_half_open_touching_allowed(self):
        rows = [(1, "BTC", "Binance", 0, 10, 1), (2, "BTC", "OKX", 10, 20, 1)]
        self.assertEqual(choose(rows), {1, 2})

    def test_symbols_independent(self):
        rows = [(1, "BTC", "Binance", 0, 10, 1), (2, "ETH", "Binance", 0, 10, 1)]
        self.assertEqual(choose(rows), {1, 2})

    def test_tie_volume(self):
        rows = [(1, "BTC", "Binance", 0, 10, 1), (2, "BTC", "OKX", 0, 10, 2)]
        self.assertEqual(choose(rows), {2})

    def test_tie_venue(self):
        rows = [(2, "BTC", "OKX", 0, 10, 5), (3, "BTC", "Binance", 0, 10, 5)]
        self.assertEqual(choose(rows), {3})

    def test_tie_id(self):
        rows = [(7, "BTC", "OKX", 0, 10, 5), (4, "BTC", "OKX", 0, 10, 5)]
        self.assertEqual(choose(rows), {4})

    def test_rejected_does_not_block(self):
        rows = [
            (1, "BTC", "Binance", 0, 10, 1),
            (2, "BTC", "Binance", 5, 30, 1),
            (3, "BTC", "Binance", 10, 20, 1),
        ]
        self.assertEqual(choose(rows), {1, 3})

    def test_long_blocks_many(self):
        rows = [(1, "BTC", "OKX", 0, 100, 0)] + [
            (i, "BTC", "OKX", i * 10, i * 10 + 5, 9) for i in range(2, 6)
        ]
        self.assertEqual(choose(rows), {1})

    def test_input_order_irrelevant(self):
        rows = [(1, "BTC", "Binance", 0, 10, 1), (2, "BTC", "OKX", 0, 10, 1),
                (3, "BTC", "OKX", 10, 12, 1)]
        self.assertEqual(choose(rows), choose(rows[::-1]))

    def test_datetime_utc(self):
        d = lambda m: datetime(2026, 1, 1, 0, m, tzinfo=timezone.utc)
        rows = [(1, "BTC", "Binance", d(0), d(10), 1), (2, "BTC", "OKX", d(5), d(8), 1)]
        self.assertEqual(choose(rows), {1})

    def test_invalid(self):
        bad = [
            (1, "BTC", "Binance", 5, 5, 1),
            (1, "BTC", "Binance", 6, 5, 1),
            (1, "BTC", "Binance", 0, 5, -1),
            (1, "BTC", "Binance", 0, 5, math.inf),
            (1, "BTC", "Binance", 0, 5, math.nan),
            (1, "BTC", "Kraken", 0, 5, 1),
            (1, "BTC", "Binance", 0.5, 5, 1),
            (1, "BTC", "Binance", datetime(2026, 1, 1), 5, 1),
            (1, "BTC", "Binance", datetime(2026, 1, 1, 0, 0, 30, tzinfo=timezone.utc), 5, 1),
        ]
        for row in bad:
            with self.subTest(row=row), self.assertRaises(ValueError):
                choose([row])

    def test_duplicate_ids(self):
        rows = [(1, "BTC", "Binance", 0, 5, 1), (1, "ETH", "Binance", 0, 5, 1)]
        with self.assertRaises(ValueError):
            choose(rows)


if __name__ == "__main__":
    unittest.main()
