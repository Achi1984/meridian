import unittest
from execution import fills, trade


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.base = (100, 101, 99, 100, 5, 2)

    def test_strict_trade_through(self):
        for d in (-1, 1):
            self.assertTrue(fills(d, 100, 100+d, 102, 98))
            self.assertFalse(fills(d, 100, 100, 102, 98))
            self.assertFalse(fills(d, 100, 100-d, 102, 98))
        self.assertFalse(fills(1, 100, 101, 102, 100))
        self.assertFalse(fills(-1, 100, 99, 100, 98))

    def test_no_passive_tp_on_fill(self):
        bars = [self.base, (101, 104, 99, 101, 2, 1), self.base]
        i, status, net, stress = trade(bars, {}, set(), 1, 3, 1, True)
        self.assertEqual((i, status), (2, 'end'))
        self.assertAlmostEqual(net, -.0009*2/3)
        self.assertAlmostEqual(stress, 2*net)
        self.assertEqual(trade(bars, {}, set(), 1, 3, -1, True)[:2], (1, 'miss'))

    def test_stop_first(self):
        bars = [self.base, (101, 107, 95, 101, 4)]
        self.assertEqual(trade(bars, {}, set(), 1, 2, 1, True)[1], 'sl')
        self.assertEqual(trade(bars, {}, set(), 1, 2, -1)[1], 'sl')

    def test_gap_and_carry(self):
        bars = [self.base, (104, 105, 103, 104, 3)]
        i, status, net, stress = trade(bars, {0: .1, 1: .001}, set(), 0, 2, -1)
        self.assertEqual((i, status), (1, 'gap'))
        self.assertAlmostEqual(net, (-4+.104-.0007*204)/150)
        self.assertAlmostEqual(stress, (-4+.104-.0014*204)/150)
        self.assertEqual(trade(bars, {}, {1}, 0, 2, -1)[:2], (1, 'missing'))
        self.assertEqual(trade(bars, {}, {0}, 0, 2, 1)[:2], (1, 'tp'))

    def test_quarantine(self):
        bars = [self.base, (100, 100, 100, 100, 0), self.base]
        self.assertEqual(trade(bars, {}, set(), 0, 3, 1)[:2], (2, 'missing'))
        self.assertEqual(trade(bars, {}, set(), 1, 3, 1)[:2], (1, 'missing'))
