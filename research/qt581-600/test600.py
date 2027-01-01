import unittest
from audit600 import fill,limit,top,pd
from compare600 import build,account

class Check(unittest.TestCase):
    def test_fill(self):
        rows=[(10,2),(12,4)]
        self.assertEqual(fill(rows,32,True),(3,32))
        self.assertEqual(fill(rows,3,False),(3,32))
        self.assertEqual(fill(rows,99,False),(6,68))
        self.assertEqual(limit('DOT',2.222),2.221)

    def test_signals(self):
        d=build()
        self.assertEqual(len(d),1534)
        self.assertTrue(d[d.minutes==120].delta.eq(0).all())
        self.assertTrue(d[d.share==0].delta.eq(0).all())
        g=d.query("cost==1 and symbol=='ALGO' and warm")
        self.assertEqual(len(g[(g.minutes<120)&(g.share>0)]),40)
        self.assertTrue(g[g.start.isin(top().start)].minutes.eq(120).all())

    def test_controls(self):
        d=build()
        g=d.query("cost==1 and warm")
        x=account(g.assign(maker=g.adaptive),2)
        self.assertAlmostEqual(x['kelly'],9.532723475,places=6)
        self.assertAlmostEqual(x['quarter'],28.71256705,places=6)

    def test_receipts(self):
        x=pd.read_csv('fills.csv')
        self.assertEqual(len(x),3)
        for side in ['in','out']:
            self.assertTrue(x[side+'_seconds'].between(1,60,inclusive='left').all())
        self.assertTrue(x.in_qty.eq(x.out_qty).all())
