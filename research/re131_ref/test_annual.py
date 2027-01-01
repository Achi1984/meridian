import unittest

from annual import annual


class AnnualTests(unittest.TestCase):
    def test_short_above_long_reduces_etf_quote(self):
        self.assertEqual(annual(2, 1, False, 120), (0.75, 0))

    def test_short_not_above_long_keeps_full_etf_quote(self):
        self.assertEqual(annual(1, 1, True, 120), (1.0, 120))
        self.assertEqual(annual(0, 1, False, 120), (1.0, 0))

    def test_january_transfers_wallet_unchanged(self):
        self.assertEqual(annual(0, 1, True, 42.5), (1.0, 42.5))


if __name__ == "__main__":
    unittest.main()
