import unittest
from report import replay, stats


class ReplayTest(unittest.TestCase):
    def setUp(self):
        self.b = [[100,100.1,99.9,100] for _ in range(256)]
        self.r = dict(direction=1,time=0,funding_time=7200,funding_paid=2)

    def run_mode(self, mode):
        return replay(self.r,self.b,mode)

    def test_following_bar_gap(self):
        self.b[15] = [100,102,98,101.5]
        self.b[16] = [99,101,98,100]
        self.assertEqual(self.run_mode('trail')['gross'],-10)
        self.assertEqual(self.run_mode('be')['legs'],'stop@1:99x1')

    def test_short_trail(self):
        self.r['direction'] = -1
        self.b[15] = [100,102,98,98]
        self.b[16] = [98,100,98,99]
        self.assertAlmostEqual(self.run_mode('trail')['gross'],12.65)
        self.assertAlmostEqual(self.run_mode('be')['gross'],2)

    def test_atr(self):
        self.b[16] = [100,100,99,99]
        self.assertAlmostEqual(self.run_mode('atr')['gross'],-5)

    def test_half_and_funding(self):
        self.b[74] = [100,102,99,101]
        self.b[75] = [99,100,99,100]
        row = self.run_mode('half')
        self.assertEqual(row['gross'],-5)
        self.assertEqual(row['funding'],1)
        self.assertAlmostEqual(row['net'],-7.995)
        self.assertAlmostEqual(row['stress'],-9.99)
        self.assertEqual(self.run_mode('half_be')['legs'],'stop@60:99x1')
        self.r['funding_time'] = 3600
        self.assertEqual(self.run_mode('half')['funding'],2)

    def test_no_lookahead(self):
        self.b[75] = [105,105,99,100]
        self.assertEqual(self.run_mode('half')['gross'],0)
        self.assertEqual(self.run_mode('60')['gross'],50)

    def test_half_then_stop(self):
        self.b[74] = [100,102,100,101]
        self.b[75] = [101,102,99,100]
        self.assertAlmostEqual(self.run_mode('half_be')['gross'],6)

    def test_drawdown_trim(self):
        rows = [dict(direction=1,net=x,stress=x-2) for x in [-2,1,7,-4,1,0]]
        result = stats(rows)
        self.assertEqual(result['dd'],4)
        self.assertEqual(result['double_ex5'],-6)
