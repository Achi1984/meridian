import unittest
import pandas as pd
import numpy as np
from run35 import validate

class Check(unittest.TestCase):
    def test_receipt(self):
        t=pd.Timestamp('2025-01-03',tz='UTC')
        h=t-pd.Timedelta(hours=1)
        rows=[[h.value//10**6,t.value,'BUY'],[h.value//10**6,h.value,'SELL']]
        d={('x',h):rows,('x',t):[[t.value//10**6,t.value,'BUY']]}
        self.assertFalse(validate(d,'x',t)['confirmed'])
        rows.append([h.value//10**6,t.value-1,'BUY'])
        a=validate(d,'x',t)
        self.assertEqual((a['known'],a['pre_buy'],a['post_buy']),(1,2,1))
        self.assertIsNone(validate({},'x',t)['known'])

    def test_frozen(self):
        z=pd.read_csv('trades.csv')
        np.testing.assert_allclose(z.price+z.credit-z.fees,z.net,atol=3e-8)
        x=z.pivot(index='coin',columns='rule',values='net')
        self.assertEqual(len(x),112)
        np.testing.assert_allclose(x.half,(x.down+x.alert)/2,atol=3e-8)
        allowed=set(pd.read_csv('validation.csv').query('confirmed').coin)
        self.assertEqual(set(z.query("rule=='confirmed'").coin),allowed)
        self.assertEqual(len(pd.read_csv('runs.csv')),60)

    def test_calendar(self):
        z=pd.read_csv('attribution.csv')
        c=pd.read_csv('../m1510/calendar.csv').set_index('coin').loc[z.coin]
        expected=np.where(c.ok_age>30,'okx_first',np.where(c.ok_age==30,'same','binance_first'))
        np.testing.assert_array_equal(expected,z.bucket)

    def test_time_boundaries(self):
        t=pd.Timestamp('2026-03-03',tz='UTC')
        h=t-pd.Timedelta(hours=3)
        rows=[[h.value//10**6-1,h.value,'BUY'],[h.value//10**6,h.value,'BUY']]
        a=validate({('x',h):rows},'x',t)
        self.assertEqual(a['known'],1)
        self.assertIsNone(a['post_buy'])
