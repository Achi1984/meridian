import unittest

from passive_ref import fill


class PassiveFillTests(unittest.TestCase):
    def test_long_requires_non_crossing_open_and_strict_trade_through(self):
        limit = 10000 * (1 - 0.0002)
        self.assertEqual(fill(1, 10000, limit + 1, limit + 2, limit - 1), limit)
        for opening, low in (
            (limit, limit - 1),
            (limit - 1, limit - 2),
            (limit + 1, limit),
            (limit + 1, limit + 0.5),
        ):
            with self.subTest(opening=opening, low=low):
                self.assertIsNone(fill(1, 10000, opening, limit + 2, low))

    def test_short_requires_non_crossing_open_and_strict_trade_through(self):
        limit = 10000 * (1 + 0.0002)
        self.assertEqual(fill(-1, 10000, limit - 1, limit + 1, limit - 2), limit)
        for opening, high in (
            (limit, limit + 1),
            (limit + 1, limit + 2),
            (limit - 1, limit),
            (limit - 1, limit - 0.5),
        ):
            with self.subTest(opening=opening, high=high):
                self.assertIsNone(fill(-1, 10000, opening, high, limit - 2))

    def test_invalid_side_is_rejected(self):
        for side in (0, 2, -2):
            with self.subTest(side=side):
                with self.assertRaises(ValueError):
                    fill(side, 10000, 10000, 10010, 9990)


if __name__ == "__main__":
    unittest.main()
