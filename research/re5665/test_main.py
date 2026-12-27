import unittest
import pandas as pd
import numpy as np
from indices import signals,account
from momentum import redemption

class Checks(unittest.TestCase):
    def test_prefix(self):
        x=pd.Series(100+np.sin(np.arange(600)/10))
        breadth=pd.Series(.5,index=x.index)
        pd.testing.assert_frame_equal(signals(x,breadth).iloc[:400],signals(x.iloc[:400],breadth.iloc[:400]))
        self.assertTrue(signals(x,breadth).wide.equals(signals(x,breadth).trend))
        self.assertFalse(signals(x,breadth-.001).wide.any())

    def test_cost_and_exit(self):
        d=pd.DataFrame(dict(ao=[100,110,115],adj=[101,108,90],hold=[True,True,False],weight=[.5]*3),index=pd.date_range('2022-01-01',periods=3))
        result,ledger=account(d,'hold','base',True)
        self.assertEqual(len(ledger),1)
        self.assertAlmostEqual(result[1],(500-.35)*1.15*.9997/1.0003-500-.35)

    def test_reconciled(self):
        a=pd.read_csv('index_trades.csv',parse_dates=['exit'])
        indices=pd.read_csv('indices.csv')
        for (era,model,cost),g in a.groupby(['era','model','cost']):
            r=indices[(indices.era==era)&(indices.model==model)&(indices.cost==cost)].iloc[0]
            self.assertEqual(len(g),r.n)
            self.assertAlmostEqual(g.pnl.sum(),r.net,4)
            self.assertTrue((g.allocated<=g.basis+1e-5).all())
            w=g.groupby(g.exit.dt.to_period('W-SUN')).pnl.sum()
            self.assertAlmostEqual(w.sum()-w.clip(lower=0).nlargest(5).sum(),r.no5weeks,4)

    def test_stocks(self):
        f=pd.read_csv('stock_flags.csv')
        self.assertEqual(len(f),8)
        self.assertFalse(f.flag.str.contains('unpriced').any())
        self.assertEqual(redemption('GMCR-201603',pd.Timestamp('2016-03-03')),92)
        a=pd.read_csv('stock_trades.csv')
        for r in pd.read_csv('stocks.csv').itertuples():
            part=a[(a.era==r.era)&(a.cost==r.cost)]
            self.assertAlmostEqual(part.pnl.sum(),r.net,3)
            self.assertTrue((part.groupby('entry').size()<=5).all())

    def test_window(self):
        b=pd.read_csv('breadth.csv',index_col=0)
        self.assertEqual(len(b),2995)
        self.assertTrue((b.coverage>=.95).all())
        self.assertLess(b.index.max(),'2026-12-01')
        a=pd.read_csv('ranking.csv')
        self.assertEqual(len(a),29)
        self.assertFalse((a.blockers=='fills_unverified').any())
