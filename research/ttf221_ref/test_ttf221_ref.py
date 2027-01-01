import unittest

from ttf221_ref import evaluate


class Ttf221Test(unittest.TestCase):
    def test_qualifies(self):
        r = evaluate([100, 100, 110], [100, 100, 101])
        self.assertAlmostEqual(r.score, 0.09)
        self.assertTrue(r.qualifies)

    def test_score_formula(self):
        r = evaluate([100, 110, 121], [100, 105, 110.25])
        self.assertAlmostEqual(r.prev_gap, 0.05)
        self.assertAlmostEqual(r.score, 0.05 - 0.05)
        self.assertFalse(r.qualifies)

    def test_negative_asset_return(self):
        r = evaluate([100, 80, 76], [100, 100, 100])
        self.assertGreater(r.score, 0)
        self.assertLess(r.asset_new, 0)
        self.assertFalse(r.qualifies)

    def test_not_stronger_than_btc(self):
        r = evaluate([100, 50, 55], [100, 100, 130])
        self.assertGreater(r.score, 0)
        self.assertLess(r.asset_new, r.btc_new)
        self.assertFalse(r.qualifies)

    def test_negative_score(self):
        r = evaluate([100, 120, 126], [100, 100, 101])
        self.assertLess(r.score, 0)
        self.assertFalse(r.qualifies)

    def test_invalid_input(self):
        for a, b in [([1, 2], [1, 2, 3]), ([1, 0, 2], [1, 2, 3]), ([1, -1, 2], [1, 2, 3]),
                     ([1, 2, float("nan")], [1, 2, 3]), ([1, 2, 3], [1, float("inf"), 3])]:
            with self.assertRaises(ValueError):
                evaluate(a, b)


if __name__ == "__main__":
    unittest.main()
