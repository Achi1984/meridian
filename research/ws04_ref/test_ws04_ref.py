import unittest

from ws04_ref import step


class StepTest(unittest.TestCase):
    def test_no_trade_no_return(self):
        r, w = step([0.5], [0.5], [0.0])
        self.assertAlmostEqual(r, 0.0)
        self.assertAlmostEqual(w[0], 0.5)

    def test_cap_and_fee(self):
        r, w = step([0.0], [1.0], [0.0], fee=0.001)
        self.assertAlmostEqual(r, -0.00025)
        self.assertAlmostEqual(w[0], 0.25 / 0.99975)

    def test_sell_funds_buy(self):
        # voll investiert: Verkauf 0.25 finanziert Kauf, Kauf wird gekürzt
        r, w = step([0.5, 0.5], [0.25, 0.75], [0.0, 0.0], fee=0.01)
        sold_cash = 0.25 * 0.99
        bought = sold_cash / 1.01
        self.assertAlmostEqual(r, -(0.25 * 0.01 + bought * 0.01))
        self.assertAlmostEqual(sum(w), 1.0 - (1 - sum(w)))
        self.assertAlmostEqual(w[1] * (1 + r), 0.5 + bought)

    def test_proportional_scaling(self):
        r, w = step([0.9, 0.0, 0.0], [0.9, 0.25, 0.25], [0.0] * 3, fee=0.0)
        self.assertAlmostEqual(w[1], 0.05)
        self.assertAlmostEqual(w[2], 0.05)
        self.assertAlmostEqual(w[1], w[2])

    def test_drift(self):
        r, w = step([0.5, 0.5], [0.5, 0.5], [0.1, -0.1], fee=0.0)
        self.assertAlmostEqual(r, 0.0)
        self.assertAlmostEqual(w[0], 0.55)
        self.assertAlmostEqual(w[1], 0.45)

    def test_no_cash_no_buy(self):
        r, w = step([1.0, 0.0], [1.0, 0.25], [0.0, 0.0], fee=0.001)
        self.assertAlmostEqual(w[1], 0.0)
        self.assertAlmostEqual(r, 0.0)

    def test_length_mismatch(self):
        with self.assertRaises(ValueError):
            step([0.0], [0.0, 0.0], [0.0])


if __name__ == "__main__":
    unittest.main()
