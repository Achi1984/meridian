import unittest
from capital import accounts,depth,shared,breakeven,kelly,net,replay


class Checks(unittest.TestCase):
    def test_roundtrip(self):
        self.assertAlmostEqual(net(100,110,1,7),.09-.0007*2.1)
        self.assertAlmostEqual(net(100,100,-.5,0),.005)
        with self.assertRaises(ValueError):
            net(100,110,float('nan'),7)

    def test_cap(self):
        x=[(0,1,100,110,0),(1,2,100,110,0)]
        self.assertAlmostEqual(replay(x,0)['end'],1200)
        with self.assertRaises(ValueError):
            replay(x+x,0)

    def test_threshold(self):
        x=[(0,1,100,110,0)]
        self.assertAlmostEqual(breakeven(x),10000*10/210,places=7)
        self.assertIsNone(breakeven([(0,1,100,99,0)]))
        for y in (2024,2026):
            row=next(a for a in accounts() if a['year']==y and a['arm']=='btc')
            self.assertAlmostEqual(row['break_even_bp'],5.091335933 if y==2024 else 19.64018213,places=6)

    def test_no_same_minute_knowledge(self):
        self.assertAlmostEqual(kelly([.01]*30),.125)
        self.assertEqual(kelly([-.01]*30),0)
        x=[(i,i+1,100,101,0) for i in range(32)]
        self.assertEqual(replay(x,0,'kelly')['active'],1)
        self.assertEqual(replay(x[:-1],0,'kelly')['active'],0)

    def test_unavailable_price(self):
        x=list(depth())
        self.assertEqual(len(x),8)
        self.assertEqual([a['pnl7'] for a in x if not a['covered']],[None])
        self.assertAlmostEqual(min(a['top_level_limit'] for a in x),381.36528)

    def test_shared(self):
        x=list(shared())
        self.assertEqual(len(x),2)
        self.assertTrue(all(0<a['peak_pct']<=25 for a in x))
        self.assertAlmostEqual(x[0]['end'],1017.074114,places=5)
