import unittest
import numpy as np
import pandas as pd
from residual import scores, evaluate, settle, positions, summary


def fixture():
    rng = np.random.default_rng(3243)
    dates = pd.date_range('2000-01-01', periods=200, tz='UTC')
    names = ['BTC','ETH'] + list('ABCDEFGHIJ')
    prices = 100*(1+rng.normal(0,.01,(200,12))).cumprod(axis=0)
    return pd.DataFrame(dict(date=dates.repeat(12), symbol=names*200,
                             eligible=1, price=prices.ravel(), funding_cash=.01))


class TestResearch(unittest.TestCase):
    def test_reference(self):
        y = pd.DataFrame(np.random.default_rng(5).normal(0,.01,(97,12)),
                         columns=['BTC','ETH']+list('ABCDEFGHIJ'))
        x = np.c_[np.ones(97), y.BTC, y.ETH, y.iloc[:,3:].mean(axis=1)]
        train = x[:90]
        beta = np.linalg.solve(train.T @ train, train.T @ y.A[:90])
        err = y.A - x @ beta
        expected = sum(err[90:]) / np.sqrt(sum(err[:90]**2)/86)
        self.assertAlmostEqual(scores(y).loc['A','residual'], expected)
        with self.assertRaises(ValueError):
            scores(y.assign(BTC=y.ETH))

    def test_causality(self):
        p = fixture()
        day = '2000-04-10'
        before = evaluate(p,day,day)
        p.loc[p.date > pd.Timestamp(day,tz='UTC'),'price'] *= 1.2
        after = evaluate(p,day,day)
        pd.testing.assert_frame_equal(before[['shorts','longs']],after[['shorts','longs']])
        p.loc[p.date == pd.Timestamp('2000-04-13',tz='UTC'),'funding_cash'] = np.nan
        with self.assertRaises(ValueError):
            evaluate(p,day,day)

    def test_cashflows(self):
        w = pd.Series([.25,-.25])
        v = settle(w,pd.Series([1.2,.9]),pd.Series([.02,.01]))
        self.assertAlmostEqual(v['net'],.075-.0025-.0011*1.025)
        self.assertAlmostEqual(v['stress'],v['net']-.005-.0011*1.025)
        self.assertAlmostEqual(v['long_net']+v['short_net'],v['net'])

    def test_summary(self):
        w = evaluate(fixture(),'2000-04-10','2000-06-12')
        table = summary(w)
        for row in table.itertuples():
            self.assertEqual(row.weeks,10)
            self.assertAlmostEqual(row.end_usd,1000+row.short_usd+row.long_usd)
            self.assertLess(row.stress_usd,row.end_usd)
            self.assertAlmostEqual(row.without_best5_usd,
                                   1000*(1+w[w.model==row.model].net.nsmallest(5)).prod())

    def test_invalid(self):
        p = fixture()
        with self.assertRaises(ValueError):
            evaluate(pd.concat([p,p]),'2000-04-10','2000-04-10')
        with self.assertRaises(ValueError):
            positions(pd.Series(np.zeros(10)))

    def test_paired(self):
        from audit import compare
        w = evaluate(fixture(),'2000-04-10','2000-06-12')
        self.assertEqual(compare(w).review[0], 'insufficient_weeks')
        with self.assertRaises(ValueError):
            compare(w.iloc[1:])
        repeated = pd.concat([w.assign(entry=w.entry+pd.Timedelta(days=70*i))
                              for i in range(6)])
        pairs = compare(repeated)
        self.assertTrue(pairs.low_bp[0] <= pairs.high_bp[0])
