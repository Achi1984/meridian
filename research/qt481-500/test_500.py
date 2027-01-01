import unittest
from portfolio500 import simulate,cluster,pd
from partial500 import fraction,D

class Risk(unittest.TestCase):
    def test_fraction(self):
        for x,y in [('0',0),('123.45',.12345),('2000',1)]:
            self.assertEqual(fraction(D(x)),y)
        with self.assertRaises(ValueError):
            fraction(D('-1'))

    def test_replica(self):
        d=pd.read_csv('years.csv')
        self.assertTrue(d.n.eq(d.known).all())
        self.assertAlmostEqual(d.query('year==2026 and cost==1').partial.item(),173.5250676,6)
        self.assertEqual(d.query('cost==1').n.sum(),267)

    def test_reserve(self):
        a=pd.DataFrame(dict(start=pd.to_datetime(['2026-01-02 01:00','2026-01-02 01:01','2026-01-02 03:00']),
            symbol=['ALGO','ADA','ALGO'],limit=[1.,1.,1.],maker=[1,1,1]))
        x,d=simulate(a)
        self.assertEqual(list(x.reserved),[1,2,2])
        self.assertAlmostEqual(d.ret.item(),.001)
        a.loc[1,'symbol']='ALGO'
        with self.assertRaises(ValueError):
            list(cluster(a))

    def test_strict(self):
        a=pd.DataFrame(dict(start=pd.date_range('2026-01-01',periods=32,freq='2h'),
            symbol='ADA',limit=1.,maker=1.))
        x,d=simulate(a)
        self.assertEqual(d.iloc[30].prior,29)
        self.assertEqual(d.iloc[30].weight,0)
        self.assertAlmostEqual(d.iloc[31].weight,.125)
        self.assertLessEqual(d.per_market.max(),1000/12)

    def test_miss(self):
        a=pd.DataFrame(dict(start=pd.date_range('2026-01-01',periods=2,freq='2min'),
            symbol='ADA',limit=[None,1.],maker=[0.,1.]))
        x,d=simulate(a)
        self.assertEqual(d.iloc[1].prior,0)
        self.assertEqual(len(d),2)
