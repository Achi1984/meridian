import unittest
from algo160 import close_price,passive,net,pd
from audit160 import shadow


class Test(unittest.TestCase):
    def test_limit(self):
        for s in (-1,1):
            self.assertIsNone(passive(s,1,.9998,1.0002,.00001))
            self.assertEqual(passive(s,1,.9997,1.0003,.00001),1-.0002*s)

    def test_rounding(self):
        self.assertAlmostEqual(passive(1,.10001,.099,.101,.00001),.09998)
        self.assertAlmostEqual(passive(-1,.10001,.099,.101,.00001),.10004)

    def test_time(self):
        p=pd.Series([100,99,110],index=pd.date_range('2026',periods=3,freq='h'))
        self.assertEqual(close_price(p,p.index[0],100,1),p.index[1]+pd.Timedelta(minutes=1))
        self.assertEqual(close_price(p,p.index[0],99,1),p.index[-1])

    def test_fee(self):
        self.assertAlmostEqual(net(-1,1,.99,1000,1,2,7),10-1-.2-.693)

    def test_misses(self):
        a=pd.read_csv('ledger.csv')
        self.assertTrue((a[a.filled==0].maker==0).all())
        self.assertEqual(a.start.nunique(),159)
        for _,z in a.groupby('start'):
            self.assertEqual(z.filled.nunique(),1)

    def test_small(self):
        a=pd.read_csv('ledger.csv',parse_dates=['start','maker_exit'])
        self.assertEqual(shadow(a.iloc[:30],'maker'),(1000,0))
