import unittest
import numpy as np
import pandas as pd
from research.ws20 import portfolio as p


class Portfolio(unittest.TestCase):
    def setUp(self):
        self.x = pd.DataFrame(np.random.default_rng(42).normal(0,.01,(21,3)),
                              index=pd.date_range("2025-01-01",periods=21,tz="UTC"),
                              columns=list("ABC"))

    def test_reference_and_causality(self):
        goals, status = p.targets(self.x)
        self.assertEqual((status=="ok").sum(),7)
        for k,r in p.ls.allocate(self.x.to_dict("list")).items():
            np.testing.assert_allclose((goals[k]*self.x).sum(axis=1),r["daily"],atol=1e-12)
        other = self.x.copy()
        other.iloc[-1] = -.7
        new, _ = p.targets(other)
        for k in goals:
            np.testing.assert_allclose(goals[k],new[k])

    def test_cash_constraint(self):
        w = np.array([1.,0.])
        r, end, trade = p.step(w,1-w,w*0,.001)
        self.assertAlmostEqual(trade[0],-.25)
        self.assertAlmostEqual(trade[1],.25*.999/1.001)
        self.assertAlmostEqual(r,-abs(trade).sum()*.001)
        self.assertAlmostEqual(sum(end),1.)

    def test_lock_and_missing(self):
        for x in [self.x.drop(self.x.index[3]),self.x.shift(),self.x.shift(freq="730D")]:
            with self.assertRaises(ValueError):
                p.compare(x)

    def test_replay(self):
        table, paths, _ = p.compare(self.x)
        self.assertEqual(len(paths.columns),10)
        self.assertTrue(table.ex5weeks.isna().all())
        self.assertTrue((paths.iloc[:14]==0).all().all())

    def test_macro_replay(self):
        rows = []
        for sid in p.macro.RULES:
            slow = sid in ("WALCL","M2SL")
            for day in pd.date_range("2024-09-01","2025-01-20"):
                rows.append([sid,day,day,100+(-1 if slow else 1)*(day.dayofyear+366*(day.year-2024))])
        v = pd.DataFrame(rows,columns=["series_id","date","realtime_start","value"])
        table, paths, _ = p.compare(self.x,v)
        self.assertEqual(len(paths.columns),20)
        self.assertIn("negative",table.group.values)
