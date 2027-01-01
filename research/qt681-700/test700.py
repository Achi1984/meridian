import unittest
from capital700 import pd,simulate,summarize
from exits700 import diag

class Budget(unittest.TestCase):
    def data(self):
        return pd.DataFrame(dict(symbol='XRP',start=pd.date_range('2022-01-01',periods=32,freq='120min'),entry=1000,net=10))
    def test_strict(self):
        r,log=simulate(self.data(),'net')
        self.assertEqual(r['active'],1)
        self.assertEqual(log[-1]['history'],30)
        self.assertAlmostEqual(r['matched'],1.25)
        self.assertAlmostEqual(r['kelly'],.625)
    def test_shared(self):
        d=self.data()
        r,log=simulate(pd.concat([d,d.assign(symbol='ALGO')]),'net')
        self.assertEqual(r['groups'],32)
        self.assertAlmostEqual(r['matched'],2.5)
    def test_block(self):
        d=self.data()
        d.loc[0,'net']=float('nan')
        self.assertEqual(simulate(d,'net')[0]['status'],'incomplete')
    def test_no_fill(self):
        d=self.data()
        d.loc[0,['net','entry']]=0
        self.assertEqual(simulate(d,'net')[0]['active'],0)
    def test_seconds(self):
        a=pd.DataFrame(dict(qty=[1,3,2],sell=[False,True,False]),index=[1000,59000,60000])
        self.assertEqual(diag(a,2,0),(60,.5))
    def test_uncovered(self):
        a=pd.DataFrame(dict(qty=[1,3,2],sell=[False,True,False]),index=[1000,59000,60000])
        self.assertEqual(diag(a,4,0),(None,.25))
