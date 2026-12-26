"""Synthetic checks of fee-exclusive depth and the year boundary."""
import unittest
from decimal import Decimal as D
from liquidity170 import LOCK, model


def sample():
    return dict(ts=str(LOCK-1),asks=[['10','3'],['11','10']],
                bids=[['9','6'],['8','8']])


class Liquidity(unittest.TestCase):
    def test_rounding_and_amounts(self):
        r=model(sample(),D(10))
        self.assertEqual(r['contracts'],9)
        self.assertEqual(r['buy_usdt'],960)
        self.assertEqual(r['roundtrip_usdt'],180)
        self.assertAlmostEqual(r['roundtrip_bp'],
                               r['spread_bp']+r['buy_depth_bp']+r['sell_depth_bp'])

    def test_missing_depth(self):
        for side in ('bids','asks'):
            b=sample()
            b[side]=b[side][:1]
            r=model(b,D(10))
            self.assertFalse(r['filled'])
            self.assertNotIn('roundtrip_bp',r)

    def test_book_rejections(self):
        for change in (dict(bids=[['10','20']]),dict(asks=[['10','0']]),
                       dict(bids=[['7','10'],['8','10']]),dict(ts=str(LOCK))):
            with self.assertRaises(ValueError):
                model(dict(sample(),**change),D(10))

    def test_no_hidden_fee(self):
        r=model(dict(sample(),asks=[['10','10']],bids=[['9','10']]),D(10))
        self.assertEqual(r['buy_usdt'],1000)
        self.assertEqual(r['roundtrip_usdt'],100)
        self.assertEqual(r['buy_depth_bp']+r['sell_depth_bp'],0)
