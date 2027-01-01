import unittest
from breakout import rank_at_15, signals, pd, np, intraday


class Checks(unittest.TestCase):
    def test_strict(self):
        self.assertEqual(signals([1]*30,20,25),[])

    def test_spacing(self):
        self.assertEqual(signals([1]*20+[2,3,4,5,.5]+[1]*6,20,25),[(20,1),(24,-1)])

    def test_sign_and_causality(self):
        x=pd.DataFrame({'BTC':[100,100,100,103,10],'X':[100,100,100,101,200],
                        'Y':[100,100,100,105,1]})
        self.assertEqual(rank_at_15(x,1).index[0],'X')
        self.assertEqual(rank_at_15(x,-1).index[0],'Y')
        pd.testing.assert_series_equal(rank_at_15(x,1),rank_at_15(x.iloc[:4],1))

    def test_cost(self):
        for s in (-1,1):
            r,h=intraday.leg(s,3,.0011,1,1,np.ones(2),np.zeros(2))
            self.assertAlmostEqual(r,-.0066)
            self.assertFalse(h)

    def test_path(self):
        self.assertEqual(intraday.leg(-1,10,.0011,1,.9,np.array([1.2,.9]),np.zeros(2)),(-1.,1))
