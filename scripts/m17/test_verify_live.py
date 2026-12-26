import unittest
from datetime import datetime, timezone

from verify_live import HOUR, verify


def snapshot(price, peer=100, volume=10):
    # Final 4h opens Friday at 20 UTC and closes Saturday at midnight.
    end = int(datetime(2026, 12, 26, tzinfo=timezone.utc).timestamp())*1000
    def bar(t, p, v):
        return dict(openTime=t, open=p, high=p, low=p, close=p, quoteVolume=v)
    def market(p, v):
        return {4: [bar(end-4*i*HOUR, 100, 10) for i in range(43,1,-1)]
                   + [bar(end-4*HOUR,p,v)],
                1: [bar(end-i*HOUR,p,v/4) for i in range(4,0,-1)]}
    return {'BTC-USDT':market(price,volume), 'ETH-USDT':market(peer,10)}


class VerificationTest(unittest.TestCase):
    def test_exact_limits(self):
        for inputs, expected in [((95,), {'rebound','lag','weekend'}),
                                 ((97,), {'weekend'}), ((105,100,20),set()),
                                 ((105,100,21),{'surge'}), ((102,106),{'lead','lag'}),
                                 ((100,104), {'lead','lag'})]:
            verify('BTC-USDT',snapshot(*inputs),expected)

    def test_reject_false_report(self):
        with self.assertRaises(ValueError):
            verify('BTC-USDT',snapshot(104),{'surge'})

    def test_price_disagreement(self):
        for sym in ['BTC-USDT','ETH-USDT']:
            data = snapshot(100)
            data[sym][1][1]['high'] += 1
            with self.assertRaisesRegex(ValueError, 'OHLC'):
                verify('BTC-USDT', data, set())

    def test_gap(self):
        data = snapshot(100)
        data['BTC-USDT'][4].pop(25)
        with self.assertRaises(ValueError):
            verify('BTC-USDT', data, set())

    def test_short_overlap(self):
        data = snapshot(100)
        data['BTC-USDT'][1].pop(0)
        with self.assertRaises(ValueError):
            verify('BTC-USDT', data, set())
