from decimal import Decimal as D
import unittest
from check61 import ledger, split_lots, SOLO, ROT, WINDOWS


class Independent(unittest.TestCase):
    def test_integer_ties(self):
        self.assertEqual(split_lots(1,1,1),(1,0))
        self.assertEqual(split_lots(1,3,2),(1,1))
        self.assertEqual(split_lots(1,4,2),(0,2))

    def test_exhaustive_small(self):
        for a in range(13):
            for b in range(13):
                for cap in range(25):
                    x,y=split_lots(a,b,cap)
                    self.assertTrue(0<=x<=a and 0<=y<=b)
                    self.assertEqual(x+y,min(a+b,cap))
                    self.assertLessEqual(abs(x*(a+b) - a*min(a+b,cap))*2,a+b)
        with self.assertRaises(ValueError):
            split_lots(2.5,3,1)

    def test_partial_and_release(self):
        t = WINDOWS['early'][0]
        rows = [[t+i,t+i+10,D(0),D(0),D(1)] for i in [0,5,10]]
        history = ledger('limit','early',14,rows,[],{str(t):[t+4,D(0),D('0.5')]})
        self.assertEqual(history[SOLO,t,t+4,'ALGO'][0],D(170))
        self.assertEqual(history[ROT,t,t+4,'ALGO'][0],D(80))
        self.assertEqual(sum(r[0] for r in history.values()),1000)
        self.assertNotIn(t+5,{k[1] for k in history})

    def test_cash_full(self):
        t = WINDOWS['early'][0]
        a = [[t,t+10,D(0),D(0),D(1)]]
        l = [[t+1,t+20,D(0),D(0),'SOL']]
        c,f = [ledger(m,'early',7,a,l,{}) for m in ['cash','full']]
        self.assertEqual(c.keys(),f.keys())
        self.assertEqual(len(c),2)
        key=ROT,t+1,t+20,'SOL'
        self.assertAlmostEqual(float(f[key][0]),2*float(c[key][0]))

    def test_end_excluded(self):
        b=WINDOWS['OKX'][1]
        with self.assertRaises(ValueError):
            ledger('fixed','OKX',7,[[b-5,b,D(0),D(0),D(1)]],[],{})


if __name__ == '__main__':
    unittest.main()
