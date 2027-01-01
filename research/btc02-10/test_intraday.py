import unittest
import pandas as pd
import numpy as np
from intraday import leg, panel, study, report, dependence


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs=panel()
        cls.t,cls.d=study(*cls.inputs)

    def test_calendar(self):
        dates,op,*_=self.inputs
        self.assertEqual(len(dates),37)
        self.assertTrue(all((y[0]-x[0]).days>=4 for x,y in zip(dates,dates[1:])))
        self.assertEqual(len(op),365*288)
        self.assertEqual(len(self.d),37*6*3)

    def test_fill(self):
        for row in self.d.itertuples():
            p=self.inputs[1][row.symbol]
            i=p.index.get_loc(str(row.date)+' 00:00:00')+row.minutes//5+1
            self.assertEqual(row.entry,p.iloc[i])
            self.assertEqual(row.exit,p.iloc[i+864])

    def test_causal(self):
        dates,op,m,f=self.inputs
        o=op.copy()
        o.loc[o.index>dates[0][0]+pd.Timedelta(minutes=5)]=50
        _,d=study(dates[:1],o,m,f)
        self.assertEqual(d.group[:6].tolist(),self.d.group[:6].tolist())
        np.testing.assert_equal(d.gap[:6].values,self.d.gap[:6].values)

    def test_barrier(self):
        for side in (-1,1):
            self.assertEqual(leg(side,10,.0011,100,100,np.array([100-10*side,100]),np.zeros(2)),(-1.,1))

    def test_fee_and_funding(self):
        for side in (-1,1):
            r,h=leg(side,3,.0011,100,100,np.array([100,100]),np.array([0,.1]))
            self.assertAlmostEqual(r,3*(-.0022-side*.001))
            self.assertEqual(h,0)

    def test_size(self):
        g=report(self.t)
        a=g[g.side=='both']
        self.assertEqual(len(a),54)
        self.assertTrue((a.kelly_n==7).all())
        self.assertTrue((a.pct>=100*(.99**37-1)-1e-8).all())

    def test_lag(self):
        o=self.inputs[1]
        d=dependence(o)
        r=o.iloc[::3].pct_change().iloc[1:]
        self.assertAlmostEqual(d.query("symbol=='ETH' and minutes==15").next_corr.iloc[0],
                               np.corrcoef(r.BTC[:-1],r.ETH[1:])[0,1])
