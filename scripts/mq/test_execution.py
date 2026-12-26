import unittest

if __package__:
    from .execution import STOP, gate, replay
else:
    from execution import STOP, gate, replay


class QueueTest(unittest.TestCase):
    def setUp(self):
        self.row = dict(at=1000, delay_ms=100, book_ms=1099, bid=100, ask=101,
                        bids=[[100, 4]], asks=[[101, 2]], side=1, limit=100)

    def simulate(self, trades):
        return replay(self.row, 3, trades, 901000, 99)

    def test_partial(self):
        out = self.simulate([(1100, 0, -1, 100, 20), (1101, 1, -1, 100, 5),
                             (1102, 2, 1, 100, 20), (901000, 3, -1, 100, 20)])
        self.assertEqual(out['filled'], 1)
        self.assertAlmostEqual(out['net'], -1.0695)

    def test_short(self):
        self.row.update(side=-1, limit=101)
        out = self.simulate([(1110, 'a', 1, 102, 2), (1120, 'b', 1, 101, 2)])
        self.assertEqual(out['markout'], 6)

    def test_reject(self):
        self.row.update(limit=101)
        out = self.simulate([(1110, 0, -1, 100, 30)])
        self.assertTrue(out['rejected'])
        self.assertEqual(out['net'], 0)

    def test_incomplete(self):
        self.row.update(limit=99)
        with self.assertRaises(ValueError):
            self.simulate([])

    def test_bad_evidence(self):
        trade = (1200, 1, -1, 100, 3)
        for trades in [[trade, trade], [trade, (1199, 2, -1, 100, 3)],
                       [(STOP, 1, -1, 100, 1)]]:
            with self.assertRaises(ValueError):
                self.simulate(trades)
        self.row.update(book_ms=1101)
        with self.assertRaises(ValueError):
            self.simulate([])

    def test_vienna(self):
        self.assertEqual(STOP, 1798758000000)
        gate(STOP-1)
        with self.assertRaises(ValueError):
            gate(STOP)
