import unittest
from unittest.mock import patch
import json
import numpy as np
import pandas as pd
import run111 as t


class Research(unittest.TestCase):
    def test_isolation(self):
        conf = list(t.configs().values())
        self.assertNotEqual(conf[0]['ledger'],conf[1]['ledger'])
        conf[0]['enabled'] = True
        with patch.object(t.Path,'read_text',return_value=json.dumps(conf)):
            with self.assertRaises(ValueError):
                t.configs()

    def test_targets(self):
        np.testing.assert_allclose(t.target('RE102',1,.75,0),[237.5]*3+[37.5])
        np.testing.assert_allclose(t.target('RE103',.75,.25,1),[237.5]*3+[50.])

    def test_momentum(self):
        x = pd.DataFrame(1.,index=range(253),columns=t.ROT)
        x.loc[252,'GLD'] = 1.5
        self.assertEqual(t.top(x),['GLD','ACWI'])
        with self.assertRaises(ValueError):
            t.top(x.iloc[1:])

    def test_timing(self):
        ix = pd.bdate_range('2013-01-01','2015-03-31')
        x = pd.DataFrame(10.,index=ix,columns=t.ROT)
        dates = x.loc['2015':].index
        first = t.build(x,dates,{0:1.})[1]
        x.loc[dates,'SHY'] = 200
        self.assertEqual(first,t.build(x,dates,{0:1.})[1])

    def test_reserve(self):
        for q in [.25,.5,.75,1]:
            w = t.reserve(q)
            self.assertEqual(w['SHY'],1-q)
            self.assertAlmostEqual(sum(w.values()),1.)

    def test_cost_band(self):
        ix = pd.bdate_range('2018-01-02',periods=3)
        quotes = np.ones((3,8))
        quotes[1:,0] = 1.03
        a = t.weights({'SPY':.5,'QQQ':.5})
        data = ix,quotes,quotes,np.zeros(3)
        fixed = t.rebalance(data,{0:a},'base',1)[1]
        self.assertEqual(fixed,t.rebalance(data,{0:a,2:a},'base',1,True)[1])
        self.assertLess(fixed,t.rebalance(data,{0:a,2:a},'base',1)[1])

    def test_blocks(self):
        ix = t.blocks(253,np.random.default_rng(42))
        self.assertEqual(ix.shape,(10000,252))
        self.assertTrue((np.diff(ix.reshape(-1,21),axis=1)==1).all())
        self.assertLess(ix.max(),253)
        self.assertGreaterEqual(ix.min(),0)

    def test_drawdown_from_start(self):
        x = np.array([900.,1000.])
        paths = np.tile([0,1],(10,1))
        np.testing.assert_allclose(t.stress(x,paths),[0,0,10,0,0],atol=1e-10)

    def test_output(self):
        a = pd.read_csv('scores.csv')
        self.assertEqual(len(a),272)
        self.assertFalse(a.duplicated(['era','model','cost','lag']).any())
        for model,conf in t.configs().items():
            b = pd.read_csv(conf['ledger']+'.csv')
            self.assertEqual(len(b),143)
            old = a.query("model==@model and lag==1 and cost=='base'")
            np.testing.assert_allclose(b.groupby('era').usd.last()-1000,old.net,atol=1e-5,rtol=0.)
