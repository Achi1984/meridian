import math, sys, unittest
sys.argv = ['x']
from stops92 import fill


class FillTest(unittest.TestCase):
    def test_short_buys_from_aggressive_buyers_after_delay(self):
        rows = [(0, 100., 9., False), (1000, 110., 1., False), (2000, 111., 9., True), (3000, 112., 1., False), (4000, 113., 9., False)]
        t, px, out = fill(rows, -1, 110., 0, 2., delays=(0, 2))
        self.assertEqual((t, px), (1000, 110.))
        self.assertAlmostEqual(out[0], 111.); self.assertAlmostEqual(out[2], 112.5)

    def test_long_uses_sellers_and_missing_liquidity(self):
        rows = [(0, 100., 1., True), (10, 90., 1., True)]
        self.assertTrue(math.isnan(fill(rows, 1, 90., 0, 2.5, delays=(0,))[2][0]))
        self.assertIsNone(fill(rows, 1, 80., 0, 1.))


if __name__ == '__main__':
    unittest.main()
