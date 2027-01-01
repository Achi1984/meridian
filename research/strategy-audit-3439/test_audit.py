import unittest
import pandas as pd
from audit import simulate, inventory


class Audit(unittest.TestCase):
    def setUp(self):
        dates = list(pd.date_range('2020-01-01',periods=10,freq='MS') + pd.offsets.MonthEnd())
        self.prices = pd.Series([10.]*9+[20.,40.,80.,160.],index=dates+list(pd.date_range('2020-11-02',periods=3)))

    def test_receipt(self):
        for lag, multiple in [(1,4),(2,2)]:
            out = simulate(self.prices,lag,.001,True)
            self.assertAlmostEqual(out['usd'],1000*.999**2*multiple)
            self.assertEqual(out['changes'],2)

    def test_equal_means_cash(self):
        self.prices.iloc[9] = 10
        self.assertEqual(simulate(self.prices,1,.001,True)['usd'],1000)

    def test_bad_price(self):
        self.prices.iloc[2] = 0
        with self.assertRaises(ValueError):
            simulate(self.prices,1,.001,True)

    def test_conflict(self):
        row = dict(strategy_id='a',verdict='STOPPEN',closed=2,unit='USD',ex_top3=0,usable=True)
        with self.assertRaises(ValueError):
            inventory(pd.DataFrame([dict(row,net_closed=x) for x in [1,2]]))


if __name__ == '__main__':
    unittest.main()
