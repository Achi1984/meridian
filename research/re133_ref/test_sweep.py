import unittest

from sweep import sweep


class SweepTests(unittest.TestCase):
    def test_positive_trend_transfers_all_available_cash(self):
        self.assertEqual(sweep(125.5, True, False), (125.5, 125.5))

    def test_non_positive_trend_transfers_nothing(self):
        self.assertEqual(sweep(125.5, False, False), (0, 0))

    def test_annual_transfer_has_no_separate_investment_amount(self):
        self.assertEqual(sweep(125.5, True, True), (125.5, 0))
        self.assertEqual(sweep(125.5, False, True), (0, 0))

    def test_zero_wallet_is_valid(self):
        self.assertEqual(sweep(0, True, False), (0, 0))

    def test_negative_wallet_is_rejected(self):
        with self.assertRaises(ValueError):
            sweep(-1, True, False)

    def test_wallet_cannot_be_boolean(self):
        with self.assertRaises(TypeError):
            sweep(True, True, False)

    def test_flags_must_be_booleans(self):
        for trend, annual in ((1, False), (True, 0)):
            with self.subTest(trend=trend, annual=annual):
                with self.assertRaises(TypeError):
                    sweep(10, trend, annual)


if __name__ == "__main__":
    unittest.main()
