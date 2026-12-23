import unittest
from stock_filter import previous, signals, simulate, targets, validate


class TestStockFilter(unittest.TestCase):
    def test_strictly_prior_session_and_weekend(self):
        dates = ['2025-01-02','2025-01-03','2025-01-06']
        market = (dates,[False,True,False])
        with self.assertRaises(ValueError):
            previous(market,dates[0])
        self.assertFalse(previous(market,dates[1]))
        for day in ('04','05','06'):
            self.assertTrue(previous(market,'2025-01-'+day))
        self.assertFalse(previous(market,'2025-01-07'))

    def test_both_required(self):
        flat = [(i,100,100) for i in range(200)]
        weak = flat[:-1]+[(199,100,90)]
        self.assertEqual(signals(weak,flat)[1],[False])
        self.assertEqual(signals(weak,weak)[1],[True])
        with self.assertRaises(ValueError):
            signals(weak,flat[:-1])

    def test_signal_delay_and_steps(self):
        rows = [(i,100,100 if i<200 else 80) for i in range(210)]
        self.assertEqual(targets(rows,'dynamic')[202:206],[1.,.25,.25,.25])
        self.assertEqual(targets(rows,'steps')[202:206],[1.,.75,.75,.50])

    def test_entry_exit_only(self):
        result = simulate([(1,100,150),(2,150,100)],[1.,1.],.0025)
        self.assertEqual(result['changes'],0)
        self.assertAlmostEqual(result['cost'],2*10000*.0025/1.0025)
        self.assertAlmostEqual(result['net'],-result['cost'])

    def test_no_missing_crypto_dates(self):
        with self.assertRaises(ValueError):
            validate([('2020-01-01',1,1),('2020-01-03',1,1)],True)
