import unittest

from breach_ref import breach


class BreachTests(unittest.TestCase):
    def test_long_and_short_adverse_price_moves(self):
        for side, safe, hit in ((1, 90, 80), (-1, 110, 120)):
            with self.subTest(side=side):
                self.assertIs(breach(100, safe, 0, side, 0, 5), False)
                self.assertIs(breach(100, hit, 0, side, 0, 5), True)

    def test_carry_sign_for_each_side(self):
        for side in (1, -1):
            with self.subTest(side=side):
                self.assertIs(breach(100, 100, 10 * side, side, 0, 10), True)
                self.assertIs(breach(100, 100, -10 * side, side, 0, 10), False)

    def test_costs_apply_to_both_prices(self):
        self.assertIs(breach(100, 80, -2, 1, 0, 5), False)
        self.assertIs(breach(100, 80, -2, 1, 100, 5), True)
        self.assertIs(breach(100, 100, 8.85, 1, 7, 10), False)
        self.assertIs(breach(100, 100, 8.85, 1, 14, 10), True)

    def test_inclusive_boundary(self):
        self.assertIs(breach(100, 100, 8.875, 1, 0, 10), False)
        self.assertIs(breach(100, 100, 9, 1, 0, 10), True)
        self.assertIs(breach(100, 100, 9.125, 1, 0, 10), True)

    def test_leverage_changes_initial_margin(self):
        self.assertIs(breach(100, 90, 0, 1, 0, 5), False)
        self.assertIs(breach(100, 90, 0, 1, 0, 10), True)


if __name__ == '__main__':
    unittest.main()
