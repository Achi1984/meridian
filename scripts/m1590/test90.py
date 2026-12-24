import unittest
import numpy as np, pandas as pd


class LedgerTest(unittest.TestCase):
    def test_ledgers(self):
        for n in ('82', '83', '84', '86', 'K1'):
            z = pd.read_csv(f'ledger_{n}.csv')
            self.assertLess(z.day.max(), '2026-11-26'); self.assertLessEqual(z.slots.max(), 4)
            np.testing.assert_allclose(z.net, z.price + z.credit - z.fees, atol=3e-8)
        s = pd.read_csv('summary.csv').set_index('rule')
        for n in ('82', '83', '84', 'K1'):
            k = n if n == 'K1' else 'M15.' + n
            self.assertAlmostEqual(s.net[k], pd.read_csv(f'ledger_{n}.csv').net.sum(), 4)

    def test_extension_only_for_winning_shorts(self):
        z = pd.read_csv('ledger_82.csv'); late = z[z.hour > 120]
        self.assertTrue((late.side == -1).all()); self.assertLessEqual(late.hour.max(), 240)

    def test_no_module_was_adopted(self):
        s = pd.read_csv('summary.csv').set_index('rule')
        self.assertTrue((s.loc[['M15.82', 'M15.83', 'M15.84', 'K1'], 'low'] < 0).all())

    def test_runner_guard(self):
        z = pd.read_csv('ledger_86.csv')
        self.assertTrue((z.side == 1).all()); self.assertLessEqual(z.hour.max(), 480)


if __name__ == '__main__':
    unittest.main()
