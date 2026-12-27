import unittest
import pandas as pd
import numpy as np
from study import maker,account,signals,CAP
from acquire import archive
from transfer import simulate

class Tests(unittest.TestCase):
    def test_limit(self):
        with self.assertRaises(ValueError):
            archive(('BTC','2027-01'))

    def test_limit_fill(self):
        bid=100*.9995
        self.assertIsNone(maker([100,101,bid,99],100,True))
        self.assertIsNone(maker([99,101,98,99],100,True))
        self.assertEqual(maker([100,101,99,100],100,True),bid)
        self.assertIsNone(maker([101,102,99,100],100,False))

    def test_partial(self):
        d=pd.DataFrame([[100.,101.,99.,100.]]*20,index=pd.date_range('2023-01-01',periods=20,freq='5min'),columns=['o','h','l','c'])
        eq,t,both=account(d,[0],('maker',30,12,8,.5))
        q=CAP*.5/(99.95*1.0008)
        self.assertAlmostEqual(eq[-1],CAP*.5+q*.5*(100.05*.9992+100*.9988))
        self.assertEqual(both,1)
        self.assertEqual(len(t),1)
        d.iloc[9]=[100,100,99,100]
        eq,t,both=account(d,[0],('maker',30,12,8,.5))
        self.assertEqual(both,0)
        self.assertAlmostEqual(eq[-1],CAP*.5+q*100*.9988)

    def test_signal(self):
        d=pd.DataFrame({'o':[100.]*90,'c':[100.]*90})
        d.loc[14,'c']=103
        self.assertEqual(len(signals(d,3)[0]),0)
        self.assertEqual(signals(d,2)[0][0],15)
        d.loc[14,'c']=104
        self.assertEqual(signals(d,3)[0][0],15)
        d.loc[40:,'c']=200
        self.assertEqual(signals(d,3)[0][0],15)

    def test_gap(self):
        d=pd.DataFrame({'Open':[100.]*50,'Close':[100.]*25+[110.]*25},index=pd.date_range('2023-01-01',periods=50,freq='5min'))
        d=d.drop(d.index[24])
        self.assertEqual(list(simulate(d))[0][2],0)

    def test_results(self):
        d=pd.read_csv('scores.csv')
        self.assertEqual(len(d),378)
        for _,g in d.groupby(['era','rule','mins','bp','maker_bp','fraction']):
            self.assertAlmostEqual(g[g.coin=='Mix'].net.item(),g[g.coin!='Mix'].net.sum(),6)
        for k,r in pd.read_csv('pre.csv').iterrows():
            self.assertEqual(r.n,r.immediate+r.later+r['none'])
        for r in pd.read_csv('edge.csv').itertuples():
            x=d[(d.era==r.era)&(d.rule==r.rule)&(d.mins==r.mins)&(d.coin=='Mix')]
            self.assertTrue(((x.bp>r.break_even_bp)==(x.net<0)).all())

    def test_depth(self):
        from depth import fill
        self.assertAlmostEqual(fill([[10,2],[11,2]],3),31)
        self.assertIsNone(fill([[10,2]],3))
        d=pd.read_csv('depth.csv')
        self.assertEqual(len(d),72)
        np.testing.assert_allclose(d.cost,d.buy-d.sell+(d.buy+d.sell)*d.fee_bp/10000,atol=2e-8)
        np.testing.assert_allclose(d.cost_bp,d.cost/d['size']*10000,atol=1e-6)
