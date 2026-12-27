import unittest
import claim


class Claim(unittest.TestCase):
    def test_no_direction_set_matches(self):
        self.assertEqual(claim.matches(compound=True), [])
        self.assertEqual(claim.matches(compound=False), [])

    def test_net_lower_bound_exceeds_claim(self):
        # 16 Siege (je > 0), ein Verlust 505.67, Trade 16 = +2218.54 => Netto >= 1712.87
        self.assertGreater(claim.lower_bound_net(), 150.40)

    def test_implied_capitals_inconsistent(self):
        fee_cap = claim.FEES / 17 / (claim.LEV * 0.0008)    # grob aus Gebühren
        loss_cap = claim.LOSS / (claim.LEV * claim.SL)
        t16_cap = claim.T16 / (claim.LEV * claim.TP)
        self.assertLess(loss_cap, claim.START / 5)
        self.assertLess(fee_cap, claim.START / 3)
        self.assertLess(loss_cap, t16_cap)  # Kapital müsste nach Verlust ~3x steigen, ohne Netto-Gewinn

    def test_fee_formula(self):
        p, f = claim.trade(1000, 1, True)
        self.assertAlmostEqual(f, 0.0004 * (20000 + 20000 * 1.018))
        _, fs = claim.trade(1000, -1, True)
        self.assertLess(fs, f)


if __name__ == "__main__":
    unittest.main()
