import unittest
from unittest.mock import patch
from datetime import date

if __package__:
    from . import binance as b
else:
    import binance as b


class BinanceTest(unittest.TestCase):
    def test_replication(self):
        actual = list(b.rows(b.HERE/'binance.csv'))
        self.assertEqual(actual, [{k:str(v) for k,v in row.items()} for row in b.build()])
        self.assertEqual(len(actual), 260)
        self.assertEqual(sum(r['phase']=='flat' for r in actual), 86)
        self.assertEqual(sum(bool(r['short_net']) for r in actual), 253)
        self.assertTrue(all(not r['long_net'] and not r['short_net'] for r in actual if not r['paid']))

    def test_window(self):
        self.assertEqual(b.valid_day('2026-11-25'), date(2026,11,25))
        with self.assertRaises(ValueError):
            b.valid_day('2026-11-26')

    def fake(self, events):
        ref = [dict(inst='a', phase='flat', day='2025-09-29', hold_before_funding='9'),
               dict(inst='b', phase='up', day='2025-10-09', hold_before_funding='1')]
        btc = {date(2025,9,28): 101, date(2025,8,29): 100}
        with patch.object(b,'prices',return_value={'BTCUSDT':btc}), patch.object(b,'rows',side_effect=[ref,events]):
            return b.compare()

    def test_overlap(self):
        data = [dict(inst=x, eligible='1', day='2025-09-29', hold_before_funding='7') for x in 'ab']
        result = self.fake(data+[dict(inst='c',eligible='0')])
        self.assertEqual(result['all'], dict(n=2,okx=7,binance=5,delta=2))
        self.assertEqual(result['both_flat'], dict(n=1,okx=7,binance=9,delta=-2))
        self.assertEqual(result['both_flat'], result['same_day'])
        self.assertIsNone(self.fake([])['all']['delta'])
        with self.assertRaises(ValueError):
            self.fake(data*2)
        with self.assertRaises(ValueError):
            self.fake([dict(data[0],hold_before_funding='nan')])
