import unittest
from evidence import sales,D
from book import daily,simulate,pd

class Check(unittest.TestCase):
    def test_bounds(self):
        rows=[(t,'0.1','10000',True) for t in (999,1000,59999,60000)]
        rows.extend([(1200,'0.11','100',True),(1400,'0.1','100',False)])
        self.assertEqual(sales(rows,0,'0.11'),D(2000))

    def test_inputs(self):
        a=pd.read_csv('fills.csv')
        self.assertTrue(a.qualified.notna().all())
        self.assertTrue((a.qualified<=a.crossed).all())
        self.assertEqual(len(a),124)
        self.assertTrue(((a.maker*a.qualified-a.strict).abs()<1e-8).all())

    def test_price(self):
        a=pd.read_csv('fills.csv').query('cost==1')
        self.assertAlmostEqual(a.maker.sum(),255.346210612,6)
        self.assertEqual(a.qualified.sum(),35)
        self.assertEqual(a.depth.sum(),56)

    def test_midnight(self):
        a=pd.DataFrame(dict(start=pd.to_datetime(['2026-01-01 21:59','2026-01-01 22:00']),filled=[True,True],r=[.01,.1]))
        z,n=daily(a,120)
        self.assertEqual(n,1)
        self.assertEqual(z.sum(),.01)

    def test_causality(self):
        a=list(simulate(pd.Series([.01]*30+[-.5])))
        self.assertTrue(all(x['w']==0 for x in a[:30]))
        self.assertAlmostEqual(a[-1]['w'],.125)

    def test_equal_split(self):
        d=pd.read_csv('daily.csv').query("cost==1 and source=='strict'")
        z=d.pivot(index='day',columns='book',values='r').fillna(0)
        self.assertLess((z.mix-(z.algo+z.btc)/2).abs().max(),1e-9)
