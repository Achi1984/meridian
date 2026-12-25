import math, sys, unittest
sys.argv = ['x']
from stops92 import fill


class FillTest(unittest.TestCase):
    def test_short_buys_from_aggressive_buyers_after_delay(self):
        rows = [(0, 100., 9., False), (1000, 110., 1., False), (2000, 111., 9., True), (3000, 112., 1., False), (4000, 113., 9., False)]
        t, px, out = fill(rows, -1, 110., 0, delays=(0, 2), need=200.)
        self.assertEqual((t, px), (1000, 110.))
        self.assertAlmostEqual(out[0], 200 / (1 + 90 / 112)); self.assertAlmostEqual(out[2], 200 / (1 + 88 / 113))

    def test_long_uses_sellers_and_missing_liquidity(self):
        rows = [(0, 100., 1., True), (10, 90., 1., True)]
        self.assertTrue(math.isnan(fill(rows, 1, 90., 0, delays=(0,), need=250.)[2][0]))
        self.assertIsNone(fill(rows, 1, 80., 0))


if __name__ == '__main__':
    unittest.main()
