import unittest

from short_ref import net


class ShortReferenceTest(unittest.TestCase):
    def test_short_profit_and_loss_use_actual_exit_turnover(self):
        self.assertAlmostEqual(net(10, 8, 100, 0, 1), 19.802)
        self.assertAlmostEqual(net(10, 12, 100, 0, 1), -20.242)

    def test_signed_funding_is_per_coin_and_not_scaled(self):
        for multiplier, cost in ((0, 0), (1, 0.198), (2, 0.396), (3, 0.594)):
            with self.subTest(multiplier=multiplier):
                self.assertAlmostEqual(net(10, 8, 100, 0.2, multiplier), 22 - cost)
                self.assertAlmostEqual(net(10, 8, 100, -0.2, multiplier), 18 - cost)

    def test_flat_price_and_zero_size(self):
        self.assertAlmostEqual(net(20, 20, 100, 0, 1), -0.22)
        self.assertEqual(net(20, 10, 0, 3, 3), 0)


if __name__ == "__main__":
    unittest.main()
