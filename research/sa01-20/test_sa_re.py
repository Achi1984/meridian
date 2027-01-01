import unittest
import numpy as np
import pandas as pd
from sa_re import orders, simulate, summary


class Risk(unittest.TestCase):
    def setUp(self):
        dates = pd.bdate_range('2020-01-01', periods=160)
        r = np.exp(.01 * np.sin(np.arange(len(dates))))
        self.p = pd.DataFrame({'RE81':r, 'RE134':r**2}, index=dates)

    def test_past_only(self):
        first = orders(self.p).index[0]
        prior = self.p.loc[:first].iloc[:-1]
        self.assertNotEqual(prior.index[-1].month, first.month)
        expected = .05 / (prior.RE81.pct_change().tail(63).std() * np.sqrt(252))
        changed = self.p.copy()
        changed.loc[first:] *= 10
        self.assertAlmostEqual(orders(changed).iloc[0].RE81, expected)

    def test_drift(self):
        p = pd.Series([10.,20.,10.])
        nav, _ = simulate(p, pd.Series([.5]), 0.)
        np.testing.assert_allclose(nav, [1000,1500,1000])

    def test_fee(self):
        nav, paid = simulate(pd.Series([10.,10.]), pd.Series([1.]), .001)
        self.assertAlmostEqual(nav.iloc[-1], 1000*.999/1.001)
        self.assertAlmostEqual(paid + nav.iloc[-1], 1000)

    def test_no_leverage(self):
        self.assertTrue((orders(self.p**.01)==1.).all().all())

    def test_invalid(self):
        with self.assertRaises(ValueError):
            orders(pd.concat([self.p,self.p]))

    def test_mix(self):
        a,b,mix = summary(self.p, .001)
        self.assertAlmostEqual(mix['end_usd'], (a['end_usd']+b['end_usd'])/2)
        self.assertLessEqual(mix['common_loss_days'],min(a['loss_days'],b['loss_days']))
