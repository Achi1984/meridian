import unittest

from cost_ref import split


class CostReferenceTests(unittest.TestCase):
    def test_long_and_short_with_signed_funding(self):
        cases = [
            (1, -2, 36),
            (-1, -2, -44),
            (1, 2, 44),
            (-1, 2, -36),
        ]
        for side, funding, expected in cases:
            with self.subTest(side=side, funding=funding):
                result, costs = split(side, 100, 120, funding, 200, False)
                self.assertAlmostEqual(result, expected)
                self.assertAlmostEqual(costs, 0.484)

    def test_maker_entry_and_exit_notional(self):
        for maker, expected in ((True, 0.364), (False, 0.484)):
            with self.subTest(maker=maker):
                result, costs = split(-1, 100, 120, 0, 200, maker)
                self.assertAlmostEqual(result, -40)
                self.assertAlmostEqual(costs, expected)

    def test_flat_price_and_zero_size(self):
        result, costs = split(1, 50, 50, 1, 100, True)
        self.assertAlmostEqual(result, 2)
        self.assertAlmostEqual(costs, 0.16)
        self.assertEqual(split(-1, 50, 40, -1, 0, False), (0, 0))

    def test_falling_exit_changes_exit_cost(self):
        result, costs = split(-1, 100, 80, 0, 200, False)
        self.assertAlmostEqual(result, 40)
        self.assertAlmostEqual(costs, 0.396)


if __name__ == "__main__":
    unittest.main()
