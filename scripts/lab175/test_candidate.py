import unittest
from candidate import codex


def bars():
    return [dict(time=i*900000, close=100., volume=100.) for i in range(96)]


class Reversal(unittest.TestCase):
    def setUp(self):
        self.a, self.b = bars(), bars()
        for row in self.a[-5:-1]:
            row['volume'] = 140
        self.a[-2]['close'], self.a[-1]['close'] = 102, 101.5

    def test_both_directions(self):
        self.assertEqual(codex(self.a, self.b), -1)
        self.a[-2]['close'], self.a[-1]['close'] = 98, 98.5
        self.assertEqual(codex(self.a, self.b), 1)

    def test_no_independent_shock_or_confirmation(self):
        self.assertEqual(codex(self.a, self.a), 0)
        self.a[-1]['close'] = 101.99
        self.assertEqual(codex(self.a, self.b), 0)
        self.a[-1]['close'] = 103
        self.assertEqual(codex(self.a, self.b), 0)

    def test_insufficient_pre_reversal_volume(self):
        self.a[-5]['volume'] = 139
        self.a[-1]['volume'] = 5000
        self.assertEqual(codex(self.a, self.b), 0)

    def test_incomplete_or_unaligned(self):
        self.assertRaises(ValueError, codex, self.a[:95], self.b)
        self.b[14]['time'] += 1
        self.assertRaises(ValueError, codex, self.a, self.b)
