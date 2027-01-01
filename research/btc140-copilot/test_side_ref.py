import unittest

from side_ref import signal


class SignalTests(unittest.TestCase):
    def test_empty_and_tied_totals(self):
        self.assertEqual(signal([]), 0)
        self.assertEqual(signal([
            (0, "buy", 2), (1, "buy", 2), (2, "buy", 2),
            (3, "sell", 6),
        ]), 0)

    def test_dominant_side_sets_direction(self):
        for side, expected in (("buy", -1), ("sell", 1)):
            with self.subTest(side=side):
                other = "sell" if side == "buy" else "buy"
                self.assertEqual(signal([
                    (59, side, 2), (0, side, 2), (30, side, 2),
                    (20, other, 5),
                ]), expected)

    def test_window_is_half_open_and_not_fixed_to_minute(self):
        self.assertEqual(signal([(1, "sell", 1), (30, "sell", 1),
                                 (60, "sell", 1)]), 1)
        self.assertEqual(signal([(1, "sell", 1), (30, "sell", 1),
                                 (61, "sell", 1)]), 0)
        self.assertEqual(signal([(0, "sell", 1), (59, "sell", 1),
                                 (60, "sell", 1), (61, "sell", 1)]), 1)

    def test_distinct_seconds_and_dominant_side_only(self):
        self.assertEqual(signal([(1, "buy", 5), (1, "buy", 5),
                                 (2, "buy", 5)]), 0)
        self.assertEqual(signal([
            (1, "sell", 1), (2, "sell", 1), (3, "sell", 1),
            (100, "buy", 10), (200, "buy", 10), (300, "buy", 10),
        ]), 0)

    def test_dominance_uses_all_rows_not_just_cluster(self):
        self.assertEqual(signal([
            (0, "sell", 1), (1, "sell", 1), (2, "sell", 1),
            (1000, "sell", 10), (10, "buy", 5), (11, "buy", 5),
        ]), 1)


if __name__ == "__main__":
    unittest.main()
