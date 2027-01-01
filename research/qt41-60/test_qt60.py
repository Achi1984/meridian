from io import StringIO
import unittest
import pandas as pd
import numpy as np
from kelly import fraction,walk,datasets,audit
from research import proxy,pairs,comparison,allocations
from shadow import evaluate


class Test60(unittest.TestCase):
    def test_root(self):
        self.assertAlmostEqual(fraction([.5,-.4]),.25)
        self.assertEqual(fraction([0,0]),0)
        self.assertEqual(fraction([.01]),1)
        self.assertEqual(fraction([-.1]),0)
        for v in [[],[float('inf')],[float('nan')],[-1]]:
            with self.assertRaises(ValueError):
                fraction(v)

    def test_prior_only(self):
        x=pd.DataFrame(dict(entry=np.arange(32)*2,exit=np.arange(32)*2+1,net=[1.]*32))
        x.loc[0,'exit']=60
        a=walk(x)
        self.assertEqual(a.prior.iloc[30],29)
        self.assertTrue(pd.isna(a.quarter.iloc[30]))
        x.loc[31,'net']=-500
        self.assertEqual(walk(x).quarter.iloc[31],.25)
        with self.assertRaises(ValueError):
            walk(pd.concat([x,x]))

    def test_portable(self):
        header='strategy_id,entry,exit,net,unit,reference,trade_id\n'
        row='abc,1,2,1,USD,1000,a\n'
        self.assertIsNone(list(evaluate(StringIO(header+row)))[0]['factor'])
        for bad in [row+row,row.replace('abc','M19.183'),row.replace('1000','500')]:
            with self.assertRaises(ValueError):
                list(evaluate(StringIO(header+bad)))

    def test_registry(self):
        reg,trades=datasets()
        d,p=audit(reg,trades)
        self.assertEqual(len(d),314)
        self.assertEqual(d.status.eq('diagnostic').sum(),8)
        self.assertEqual(p.strategy_id.nunique(),85)
        self.assertTrue(p.dropna(subset=['quarter']).prior.ge(30).all())
        self.assertFalse(d.operational.any())
        self.assertTrue(d[d.status=='protected'].full.isna().all())
        trades.loc[0,'net']+=10
        with self.assertRaises(ValueError):
            audit(reg,trades)

    def test_targets(self):
        x=allocations()
        np.testing.assert_allclose(x.SPY+x.QQQ+x.GLD+x.etf_cash,100)
        self.assertEqual(len(x),143)
        self.assertEqual(set(x.btc_usd_goal),{0,50})

    def test_proxy(self):
        self.assertAlmostEqual(proxy(100,110,-1,1,10),-103.1)
        a=pairs()
        self.assertTrue((a.proxy7>a.proxy14).all())
        self.assertAlmostEqual(a.model.sum(),comparison()['paper']['net'])

    def test_no_fill(self):
        d=comparison()
        self.assertIsNone(d['verified_fill_result'])
        self.assertIsNone(d['joint_return'])
        self.assertIsNone(d['mt']['corrected_net'])

    def test_overlap(self):
        from overlap import exposures
        x=exposures()
        self.assertEqual(set(x[x.direct_overlap].symbol),{'SPY','QQQ','BTC'})
        self.assertAlmostEqual(x.MT_pct.sum(),-27.58)
        self.assertEqual(x.loc[x.symbol=='EWY','MT_pct'].item(),-1.18)

    def test_benchmark(self):
        d,p=audit(*datasets())
        for row in d.query("status=='diagnostic'").itertuples():
            g=p[(p.strategy_id==row.strategy_id)&p.quarter.notna()]
            self.assertTrue(g.quarter.between(0,.25).all())
            self.assertAlmostEqual(row.constant_quarter,g.net.sum()/4)
            self.assertAlmostEqual(row.scaled_same_trades,(g.net*g.quarter).sum())
