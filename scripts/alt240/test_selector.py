import unittest
from selector import BAR, select


class SelectionTest(unittest.TestCase):
    def setUp(self):
        self.bars = [dict(time=k*BAR, open=100., close=99., volume=100.) for k in range(97)]
        self.btc = [dict(b) for b in self.bars]
        self.bars[-1]['volume'] = 200

    def test_past_only_and_thresholds(self):
        self.assertTrue(select(self.bars, self.btc, 97))
        self.assertTrue(select(self.bars+[None], self.btc+[None], 97))

    def test_volume(self):
        self.bars[-1]['volume'] = 199
        self.assertFalse(select(self.bars, self.btc, 97))

    def test_impact(self):
        self.bars[-1]['close'] = 95.
        self.assertFalse(select(self.bars, self.btc, 97))

    def test_regime(self):
        self.btc[-1]['close'] = 98.99
        self.assertFalse(select(self.bars, self.btc, 97))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            select(self.bars, self.btc, 96)
        self.btc[-3]['time'] += BAR
        with self.assertRaises(ValueError):
            select(self.bars, self.btc, 97)
