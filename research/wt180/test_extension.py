import run  # install sibling research paths
import unittest
from unittest.mock import patch
import extension as e


class TestExtension(unittest.TestCase):
    def test_ticker_timestamps(self):
        day = e.stamp(2021,1)
        events = {e.f._index(day):[(i,1) for i in range(3)]}
        def ticker(task):
            self.assertEqual(task[-1],{day*1000,(day+e.BAR)*1000})
            return {day*1000:(day*1000,[123])},'tick','digest',None
        with patch.object(e.collect,'_sample',return_value=('SOL',events,'url','sha',None)), \
             patch.object(e,'sample',side_effect=ticker), \
             patch.object(e,'_market',return_value=[]), \
             patch.object(e,'_funding',return_value=({},set())):
            data = e.load(2021,1)
        self.assertEqual(set(data['events']),{96})
        self.assertEqual(data['oi'],{96:123})

    def test_partial_price_grid(self):
        day = e.stamp(2026,12)
        def daily(s,d):
            if d!=day:
                return {},{},('unavailable','missing')
            return {e.index(d):(2,3,1,2,1,1)}, {}, None
        with patch.object(e.f,'rows',side_effect=OSError()),patch.object(e,'_klines',side_effect=daily):
            data = e._market('BTC',day,day+2*e.DAY,lambda *_:'url',{}, {})
        self.assertEqual(len(data),288)
        self.assertEqual(data[96][0],2)
        self.assertIsNone(data[192])

    def test_unknown_funding(self):
        day = e.stamp(2026,12)
        with patch.object(e.f,'rows',side_effect=OSError()),patch.object(e,'_read',side_effect=OSError()):
            rates,gaps = e._funding(day,day+e.DAY,lambda *_:'url',{}, {})
        self.assertFalse(rates)
        self.assertEqual(gaps,set(range(96,192,16)))

    def test_settlement_gap(self):
        day = e.stamp(2021,1)
        with patch.object(e.f,'rows',return_value=[[day,8,.01],[day+64*e.BAR,8,.02]]):
            rates,gaps = e._funding(day,day+e.DAY,lambda *_:'url',{}, {})
        self.assertEqual(rates,{96:.01,160:.02})
        self.assertEqual(gaps,{128})
