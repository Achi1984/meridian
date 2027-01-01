from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research/wt150-claude"))
from tape_ref import first_fill


class FirstFillTest(unittest.TestCase):
    def test_long_fill(self):
        p = [(500, 90, True), (1000, 101, True), (2000, 99, True)]
        self.assertEqual(first_fill(1, 100, p), 2000)

    def test_short_fill(self):
        p = [(1000, 99, False), (3000, 101, False)]
        self.assertEqual(first_fill(-1, 100, p), 3000)

    def test_long_needs_buyer_maker(self):
        self.assertIsNone(first_fill(1, 100, [(1000, 101, True), (2000, 99, False)]))
        self.assertEqual(first_fill(1, 100, [(1000, 101, True), (2000, 99, False), (3000, 98, True)]), 3000)

    def test_short_needs_not_maker(self):
        self.assertIsNone(first_fill(-1, 100, [(1000, 99, False), (2000, 101, True)]))

    def test_price_equal_limit_not_fill(self):
        self.assertIsNone(first_fill(1, 100, [(1000, 101, True), (2000, 100, True)]))
        self.assertIsNone(first_fill(-1, 100, [(1000, 99, False), (2000, 100, False)]))

    def test_first_price_must_be_strict(self):
        self.assertIsNone(first_fill(1, 100, [(1000, 100, True), (2000, 99, True)]))
        self.assertIsNone(first_fill(1, 100, [(1000, 99, True), (2000, 98, True)]))
        self.assertIsNone(first_fill(-1, 100, [(1000, 100, False), (2000, 101, False)]))
        self.assertIsNone(first_fill(-1, 100, [(1000, 101, False), (2000, 102, False)]))

    def test_window_bounds(self):
        # Print bei 999 zählt nicht, erster im Fenster ist 1000
        self.assertEqual(first_fill(1, 100, [(999, 50, True), (1000, 101, True), (1001, 99, True)]), 1001)
        self.assertEqual(first_fill(1, 100, [(1000, 101, True), (1000, 99, True)]), 1000)
        # 900000 ist ausgeschlossen, 899999 eingeschlossen
        self.assertIsNone(first_fill(1, 100, [(1000, 101, True), (900000, 99, True)]))
        self.assertEqual(first_fill(1, 100, [(1000, 101, True), (899999, 99, True)]), 899999)
        self.assertIsNone(first_fill(-1, 100, [(1000, 99, False), (900000, 101, False)]))

    def test_empty_and_outside(self):
        self.assertIsNone(first_fill(1, 100, []))
        self.assertIsNone(first_fill(1, 100, [(0, 101, True), (900000, 99, True)]))

    def test_invalid_direction(self):
        with self.assertRaises(ValueError):
            first_fill(0, 100, [])


if __name__ == "__main__":
    unittest.main()
