from types import SimpleNamespace
import unittest
import numpy as np
import pandas as pd
from exposure import close_values,positions


class Exposure(unittest.TestCase):
    def test_asset_order(self):
        actual=close_values(7.,np.array([2.,3.,5.]),np.array([11.,13.,17.]))
        np.testing.assert_array_equal(actual,[7.,85.,39.,22.])

    def fixture(self):
        # Isolate scheduling and closing liquidation with flat ETF quotes.
        def trade(v,c,t,f):
            change=min(t-v,c/(1+f))
            charge=abs(change)*f
            return v+change,max(0.,c-change-charge),charge

        e=SimpleNamespace(
            s=SimpleNamespace(FEES={'base':(0.,0.)},trade=trade),
            p=SimpleNamespace(old=SimpleNamespace(interest=lambda *args:0.)),
            solve=lambda v,c,*args:v.sum()+c)
        data=(pd.date_range('2020-01-02',periods=3),np.arange(3),
              np.ones((3,3)),np.ones((3,3)),np.zeros(3),np.zeros(3),np.ones(3),{0:(1.,0.,0.)})
        return e,data

    def test_lag_and_liquidation(self):
        e,data=self.fixture()
        for lag in (2,3):
            rows=list(positions(e,data,'base',lag))
            if lag==3:
                np.testing.assert_array_equal(rows[0][2:],np.zeros(4))
            np.testing.assert_array_equal(rows[lag-2][2:],[0.,142.5,142.5,142.5])
            np.testing.assert_array_equal(rows[-1][2:],np.zeros(4))
            self.assertEqual(rows[-1][1],600.)

    def test_btc_cap_and_sale(self):
        e,data=self.fixture()
        data[-1][0]=(1.,0.,1.)
        data[-2][1:]=2.
        rows=list(positions(e,data,'base',2))
        self.assertAlmostEqual(rows[1][2],30.)
        self.assertEqual(rows[-1][2],0.)
        self.assertGreater(rows[-1][1],600.)

    def test_bad_schedule(self):
        e,data=self.fixture()
        with self.assertRaises(ValueError):
            list(positions(e,data,'base',1))
