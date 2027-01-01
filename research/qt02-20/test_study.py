import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
import numpy as np
import pandas as pd
from demo import fixture
from trader import journal, replay, VERSION
from forward20 import compare
from study import analyze, warnings, controls, full, stats, ledger, mt_report, classify


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = analyze()

    def test_pinned(self):
        actual = self.out['portfolio'].query("kind=='QT01'")
        prior = pd.read_csv('../qt01/benchmark.csv',dtype={'lag':str})
        both = actual.merge(prior,on=['era','cost','lag','model'],validate='one_to_one')
        self.assertEqual(len(both),16)
        for a,b in [('end_usd','equity'),('fees_usd','fees'),('cagr_pct_x','cagr_pct_y'),
                    ('dd_pct','max_dd_pct'),('annual_vol_pct_x','annual_vol_pct_y')]:
            np.testing.assert_allclose(both[a],both[b],rtol=0,atol=1e-7)

    def test_mix(self):
        for _,g in self.out['portfolio'].groupby(['era','cost','lag']):
            self.assertEqual(len(g),5)
            self.assertAlmostEqual(g.query("kind=='QT01'").end_usd.mean(),
                                   g.query("kind=='fixed_initial'").end_usd.iloc[0])

    def test_no_future(self):
        x = pd.Series(100+np.sin(np.arange(130)))
        y = x.copy()
        y.iloc[100:] = 300
        pd.testing.assert_series_equal(classify(x)[:101],classify(y)[:101])

    def test_complete(self):
        counts = self.out['phase'].groupby(['era','cost','lag']).days.sum()
        pd.testing.assert_series_equal(counts,self.out['pair'].set_index(['era','cost','lag']).days)

    def test_warning(self):
        w = warnings([100,95,96,94,94])
        self.assertEqual((w['warned'],w['hits'],w['missed'],w['recovery_days']),(2,0,2,1))
        self.assertEqual(w['false_alarms'],2)
        for x in ([100,0],[100,float('nan')],[3]):
            with self.assertRaises(ValueError):
                warnings(x)

    def test_full(self):
        x,paid = full([4,8],.001)
        self.assertAlmostEqual(x[-1],2000*.999/1.001)
        self.assertAlmostEqual(paid,3/1.001)

    def test_controls(self):
        nav = pd.DataFrame({'a':[900,1200,1100],'b':[900,1200,1100]},
                           index=pd.date_range('2020-01-01',periods=3,freq='MS'))
        r = controls(nav)
        self.assertEqual(r['ge_re134'],10000)
        self.assertAlmostEqual(r['median_usd'],1100)
        self.assertEqual(r,controls(nav))

    def test_ledger(self):
        self.assertEqual(stats([-1,-2,0,-4])['longest_loss'],2)
        base,stress = ledger()
        self.assertEqual(len(base),9)
        self.assertTrue(all(stress<base))
        self.assertAlmostEqual(stats(stress)['without_top3'],.28797873757)

    def test_mt(self):
        r = mt_report()
        self.assertEqual((r['expected_cells'],r['recorded_cells']),(135,0))
        self.assertIsNone(r['corrected_historical_net'])

    def test_forward(self):
        cal,bars = fixture()
        with tempfile.TemporaryDirectory() as d:
            paths = [Path(d)/m for m in ['RE134','RE81']]
            def save(path,n):
                cfg = dict(version=VERSION,kind='model',symbol=path.name,cost='base',
                           terminal=False,freeze=str(cal[119]))
                journal(path,json.dumps(cfg,sort_keys=True),replay(cal,bars[:n],'base'))
            for p in paths:
                save(p,120)
            self.assertIsNone(compare(*paths)['half_each_return_pct'])
            save(paths[0],140)
            with self.assertRaises(ValueError):
                compare(*paths)
            save(paths[1],140)
            r = compare(*paths)
            self.assertEqual(r['RE134']['sessions'],20)
            self.assertAlmostEqual(r['half_each_return_pct'],r['RE134']['return_pct'])
            with sqlite3.connect(paths[0]) as db:
                db.execute("DELETE FROM qt01_events WHERE day=?",(str(cal[5]),))
            with self.assertRaises(ValueError):
                compare(*paths)
