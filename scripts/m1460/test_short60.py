import unittest
from short60 import strict


class ShortGate(unittest.TestCase):
    def setUp(self):
        self.bars = [(100, 100, 98, 99.16, 1)] * 5 + [(100,100,100,100,1)]
        self.q = [0] + [250000] * 4 + [1e9]

    def test_equal_threshold_and_future_funding(self):
        self.assertTrue(strict(self.bars, self.q, {4:0,5:-.002}, 5))
        self.assertFalse(strict(self.bars, self.q, {4:-.002,5:.003}, 5))

    def test_last_known_only(self):
        for rates in ({5:.005}, {0:.002,4:None}, {}):
            self.assertFalse(strict(self.bars, self.q, rates, 5))

    def test_turnover(self):
        self.q[1] -= 1
        self.assertFalse(strict(self.bars, self.q, {4:0}, 5))

    def test_weak_decline(self):
        self.bars[4] = (100,100,98,99.161,1)
        self.assertFalse(strict(self.bars, self.q, {4:0}, 5))
