import unittest
import pandas as pd
from study import share,screen

class Study(unittest.TestCase):
    def test_weighted(self):
        self.assertAlmostEqual(share([[1,0]]*6+[[6,6]]),.5)
        self.assertIsNone(share([[1,0]]*6))
        with self.assertRaises(ValueError):
            share([[1,2]]*7)

    def test_boundaries(self):
        self.assertEqual(screen(100,120,101,100,.5,.49),(False,True,True))
        self.assertEqual(screen(100,120,99,99,.5,.5),(True,False,False))
        self.assertEqual(screen(100,120,101,90,.5,None),(True,None,None))

    def test_partition(self):
        x=pd.read_csv('features.csv')
        self.assertEqual(len(x),549)
        self.assertTrue(x.coin.is_unique)
        self.assertTrue((x.down==(x.o29<x.o1)).all())
        self.assertTrue((x.fade==(x.recent<x.prior)).all())
        self.assertTrue((x.day<'2026-11-26').all())
        self.assertFalse(x.loc[x.book,'lag'].isna().any())
        self.assertEqual((x.book&(x.lag==0)).sum(),65)

    def test_ledgers(self):
        s=pd.read_csv('summary.csv')
        for group in ('same','verified','external'):
            z=pd.read_csv(group+'.csv')
            self.assertFalse(z.duplicated(['coin','rule']).any())
            for name,v in z.groupby('rule'):
                r=s[(s.group==group)&(s.rule==name)].iloc[0]
                self.assertEqual(r.n,len(v))
                self.assertAlmostEqual(v.net.sum(),r.net,places=5)
                weeks=v.groupby(pd.to_datetime(v.day).dt.strftime('%G-%V')).net.sum()
                self.assertAlmostEqual(weeks.sum()-weeks.clip(lower=0).nlargest(5).sum(),r.ex5,places=5)
        t=pd.read_csv('results.csv')
        self.assertFalse(t.duplicated(['group','rule','bps','slip','omit']).any())
