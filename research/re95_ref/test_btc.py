import unittest

from research.re95_ref.btc import trade


class TradeTests(unittest.TestCase):
    def test_buy_to_target_charges_fee_against_cash(self):
        self.assertEqual(trade(100, 50, 140, 0.01), (140, 9.6, 0.4))

    def test_buy_is_capped_by_cash_including_fee(self):
        new_value, cash, costs = trade(0, 10, 100, 0.1)

        self.assertAlmostEqual(new_value, 10 / 1.1)
        self.assertAlmostEqual(cash, 0)
        self.assertAlmostEqual(costs, (10 / 1.1) * 0.1)

    def test_sale_adds_net_proceeds_to_cash(self):
        self.assertEqual(trade(100, 5, 40, 0.02), (40, 63.8, 1.2))

    def test_unchanged_target_has_no_cost(self):
        self.assertEqual(trade(100, 5, 100, 0.02), (100, 5, 0))

    def test_rejects_negative_inputs(self):
        with self.assertRaises(ValueError):
            trade(100, -1, 120, 0.01)

    def test_rejects_non_finite_inputs(self):
        with self.assertRaises(ValueError):
            trade(100, 5, float("inf"), 0.01)


if __name__ == "__main__":
    unittest.main()
