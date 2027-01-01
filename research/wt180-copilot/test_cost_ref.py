from unittest import TestCase

from cost_ref import returns


class CostReferenceTest(TestCase):
    def test_long_and_short_with_price_weighted_funding(self):
        # A 150-unit account has one unit of position at an entry of 100.
        carry = [(110, 0.001), (120, -0.0005)]
        for direction in (1, -1):
            with self.subTest(direction=direction):
                actual = returns(100, 120, direction, carry)
                expected = tuple(
                    (direction * (20 - 0.05) - fee) / 150
                    for fee in (0.154, 0.308, 0.462)
                )
                self.assertIsInstance(actual, tuple)
                self.assertEqual(len(actual), 3)
                for result, value in zip(actual, expected):
                    self.assertAlmostEqual(result, value, places=14)

    def test_flat_price_still_pays_both_sides(self):
        for direction in (1, -1):
            for result, fee in zip(returns(100, 100, direction, []), (0.14, 0.28, 0.42)):
                self.assertAlmostEqual(result, -fee / 150, places=14)

    def test_funding_at_exit_is_included(self):
        for direction in (1, -1):
            baseline = returns(100, 90, direction, [])
            funded = returns(100, 90, direction, [(90, 0.002)])
            for plain, with_funding in zip(baseline, funded):
                self.assertAlmostEqual(with_funding - plain, -direction * 0.18 / 150, places=14)

    def test_invalid_prices_and_direction(self):
        for p, q, direction in ((0, 100, 1), (-1, 100, 1), (100, 0, 1),
                                (100, -1, 1), (100, 100, 0), (100, 100, 2)):
            with self.subTest(p=p, q=q, direction=direction):
                with self.assertRaises(ValueError):
                    returns(p, q, direction, [])
