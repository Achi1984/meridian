import unittest
import numpy as np
from historical import load, forecast, lag, portfolio, read_series, QF, models, intervals


class Validation(unittest.TestCase):
    def setUp(self):
        self.data, self.years = load()

    def test_calendar(self):
        self.assertEqual(len(self.years),409)
        self.assertEqual(np.unique(self.years,return_counts=True)[1].tolist(),[36,366,7])

    def test_original_qf(self):
        for k in ['ETH','ALGO','WLD']:
            x,m = self.data[k],self.data['BTC']
            old,s = models(x,m),forecast(x,m)
            for name in ['garch','ewma','kalman','rolling']:
                ref = old['qf10_variance_mse' if name in ['garch','ewma'] else 'qf12_attribution_mse'][name]
                self.assertAlmostEqual(s[name].mean(),ref,14)

    def test_no_future(self):
        x,m = self.data['WLD'],self.data['BTC']
        before = forecast(x[:130],m[:130])
        full = forecast(x,m)
        for k in before:
            np.testing.assert_array_equal(before[k],full[k][:70])
        for name in ['ewma_weight','garch_weight']:
            self.assertAlmostEqual(full[name][70], models(x[:130],m[:130])['qf11_next_fraction'][name.removesuffix('_weight')])

    def test_rms_boundary(self):
        x = np.full(62,.02)
        x[60] = .09
        self.assertAlmostEqual(forecast(x)['rms20'][0],np.log(.03*np.sqrt(2*np.pi))+4.5)

    def test_lag_alignment(self):
        a = np.arange(100)-70
        mask = np.ones(40,dtype=bool)
        for k in [1,2]:
            b = np.roll(a,k)/10000
            s = lag(a,b,k,mask)
            self.assertAlmostEqual(s['corr'],1)
            self.assertAlmostEqual(s['after22_bp'],np.mean([abs(v)-22 if v else 0 for v in a[60-k:100-k]]))

    def test_portfolio(self):
        rows = read_series(QF/'weeks.csv')
        p = portfolio()
        for key, stress in [('base',0),('double_cost',1),('without_best_five',0)]:
            returns = [sum(n[i]-stress*c[i] for n,c in rows.values())/2 for i in range(53)]
            if key=='without_best_five':
                for _ in range(5):
                    returns.remove(max(returns))
            balance = high = 1000.
            dd = 0.
            for x in returns:
                balance += balance*x
                high = max(high,balance)
                dd = max(dd,1-balance/high)
            self.assertAlmostEqual(balance,p[key]['usd'])
            self.assertAlmostEqual(dd,p[key]['max_dd'])

    def test_paired(self):
        self.assertEqual(intervals(np.zeros((40,2))),[[0.,0.],[0.,0.]])
