import unittest
import pandas as pd
from replay440 import bar,run

class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run()
        cls.d=pd.read_csv('ledger.csv')
        cls.s=pd.read_csv('summary.csv')

    def test_clocks(self):
        d=self.d
        self.assertFalse(d.duplicated(['name','start','clock','scale']).any())
        self.assertTrue((d.entry<d.end).all())
        self.assertEqual(len(d.query("scale==1 and clock=='observed'")),39)
        self.assertEqual(list(pd.read_csv('common.csv').n),[21]*4)
        x,=pd.read_csv('excluded.csv').itertuples()
        self.assertEqual(x.entry,x.end)
        self.assertEqual(x.start,1797438600000)

    def test_identity(self):
        for r in self.s.itertuples():
            self.assertAlmostEqual(r.taker-r.missed+r.avoided,r.matched,6)
            self.assertAlmostEqual(r.maker-r.taker,r.delta,6)
        self.assertTrue((self.d.query('filled==0').maker==0).all())

    def test_stress(self):
        for col in ['maker','taker']:
            a=self.d.pivot(index=['name','clock','start'],columns='scale',values=col)
            self.assertTrue((a[2]<=a[1]).all())

    def test_bar(self):
        r=[120000,2,3,1,2,10,'1']
        data={'ALGO:120000':r}
        self.assertEqual(bar(data,'ALGO-120',60000)[0],120000)
        r[-1]='0'
        with self.assertRaises(ValueError):
            bar(data,'ALGO-120',60000)

    def test_fee(self):
        for r in self.s.itertuples():
            self.assertAlmostEqual(r.maker-r.same_fee,r.scale*r.fills*(.11 if r.name=='WLD' else .5),6)
