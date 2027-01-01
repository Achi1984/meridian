import unittest
import numpy as np
import pandas as pd
from passive61 import hold, report


class Passive(unittest.TestCase):
    def test_exact_reserve_and_drift(self):
        p = pd.Series([50., 100., 50.])
        nav, fee = hold(p, .5, 0)
        np.testing.assert_allclose(nav, [1000, 1500, 1000])
        self.assertEqual(fee, 0)

    def test_fees(self):
        x = pd.Series([10., 20., 30.])
        for f in [.001, .0025]:
            nav, fee = hold(x, .5, f)
            self.assertAlmostEqual(nav.iloc[-1], 500 + 1500 * (1-f)/(1+f))
            self.assertAlmostEqual(fee, 2000 * f/(1+f))
            full, _ = hold(x, 1, f)
            np.testing.assert_allclose(nav, 500 + .5 * full)

    def test_bad_values(self):
        for bad in [np.nan, 0, np.inf, -1]:
            with self.assertRaises(ValueError):
                hold(pd.Series([100., bad]), .5, .001)

    def test_all_cases(self):
        data = report()
        keys = ['era', 'cost', 'lag']
        self.assertEqual(data.shape[0], 40)
        self.assertTrue((data.groupby(keys).model.nunique() == 5).all())
        self.assertTrue((data.groupby(keys)[['start','end','intervals']].nunique()==1).all().all())
        self.assertTrue((data.query("model=='cash'").end_usd == 1000).all())
        prior = pd.read_csv('re_result.csv').query("model!='mix'")
        idx = keys + ['model']
        ref = prior.set_index(idx)
        selected = data.set_index(idx).loc[ref.index]
        for field in ['cagr_pct','dd_pct','end_usd','vol_pct','worst_day_pct','overlay_cost_usd']:
            np.testing.assert_allclose(selected[field], ref[field], rtol=0, atol=5.1e-9)
