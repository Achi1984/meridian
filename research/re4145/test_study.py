import unittest
import pandas as pd
import numpy as np
from study import detect,orders,replay,CAP
from data import data


class TestResearch(unittest.TestCase):
    def test_limit(self):
        with self.assertRaises(ValueError):
            data('BTC','2024-01-29','2027-01-01',[])

    def test_ties(self):
        self.assertEqual(detect([100,104,100,104,100])[0].tolist(),[True,True,False])
        self.assertFalse(detect([100,101,103,103,103]).any())
        self.assertFalse(detect([100,104,np.nan,104,100]).any())

    def test_prefix(self):
        seq=[100,99,104,103,102,107,98]
        np.testing.assert_array_equal(detect(seq),detect(seq+[800,1])[:3])

    def test_fill(self):
        df=pd.DataFrame({'open':[1.]*20,'close':[2.]*20},index=pd.date_range('2023-01-01',periods=20,freq='15min'))
        df.iloc[10,0]=3
        eq,t,_=replay(df,[True]*10,7,15)
        self.assertEqual(len(t),2)
        self.assertEqual(t[1][0],t[0][2])
        self.assertEqual(t[0][1],df.index[6])
        self.assertAlmostEqual(eq[-1],CAP*3*(9993/10007)**2)
        df.iloc[8,0]=np.nan
        self.assertEqual(replay(df,[True],7,15)[2],1)

    def test_skew(self):
        for weight in np.linspace(0,1,101):
            bid,ask=orders(weight,True)
            self.assertAlmostEqual(bid+ask,200)
            self.assertEqual((ask,bid),orders(1-weight,True))
            self.assertEqual(orders(weight,False),(100,100))
            self.assertGreaterEqual(min(bid,ask),0)
            self.assertGreaterEqual((.5-weight)*(bid-ask),0)

    def test_totals(self):
        df=pd.read_csv('scores.csv')
        self.assertEqual(len(df),126)
        for _,g in df.groupby(['era','rule','bp','delay']):
            self.assertAlmostEqual(g[g.coin=='Mix'].net.item(),g[g.coin!='Mix'].net.sum(),5)
            self.assertEqual(g[g.coin=='Mix'].n.item(),g[g.coin!='Mix'].n.sum())
