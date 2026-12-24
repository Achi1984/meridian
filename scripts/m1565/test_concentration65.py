import math
import unittest

from concentration65 import concentration


class ConcentrationTest(unittest.TestCase):
    def test_denominator_and_losses(self):
        r = concentration([-15, 5, 7, 2, 2, 2, 2, 0])
        self.assertAlmostEqual(r["share5"], 90)
        self.assertEqual(r["ex5trades"], -13)
        self.assertEqual(r["share10"], 100)
        self.assertEqual(r["ex10trades"], -15)
        self.assertEqual(r["ex20trades"], -15)
        self.assertEqual(r["share_pct"], 35)
        self.assertEqual(r["ex_pct"], -2)

    def test_round_up_count_all_trades(self):
        self.assertEqual(concentration([1, 2, 3] + [0]*17)["ex_pct"], 3)
        self.assertEqual(concentration([1, 2, 3] + [0]*18)["ex_pct"], 1)

    def test_undefined_shares(self):
        for v in ([], [0], [-4, -5]):
            for key, x in concentration(v).items():
                if key.startswith("share"):
                    self.assertTrue(math.isnan(x))
                else:
                    self.assertEqual(x, sum(v))

    def test_bad_values(self):
        for x in (math.nan, math.inf, -math.inf):
            with self.assertRaises(ValueError):
                concentration([1, x])
