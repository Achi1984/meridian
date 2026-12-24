import unittest
from maker import CUTOFF, audit


class MakerTest(unittest.TestCase):
    def setUp(self):
        self.state = dict(start=1, observed_until=8, live=False, mode='maker',
                          orders=1, fills=1, closed=1, expired=0, realized=-20,
                          positions={}, pending={})
        self.order = dict(coin='X', signal=2, at=3, exchange_ms=2, limit=900,
                          bid=999, ask=1001, spread_bp=20)
        self.fill = dict(action='fill', coin='X', at=4, qty=1, order=self.order)
        self.exit = dict(action='exit', at=7, coin='X', net=-20,
                         position=dict(at=4, qty=1, signal=2, entry=900))

    def rows(self):
        return [self.exit, self.fill, dict(self.order, action='post')]

    def test_strict_threshold(self):
        self.assertEqual(audit(self.state, self.rows())['delta'], 20)
        self.order.update(bid=999.5, ask=1000.5, spread_bp=10)
        self.assertEqual(audit(self.state, self.rows())['delta'], 0)

    def test_bad_match(self):
        for rows in [self.rows()[:-1], self.rows()+[self.exit],
                     self.rows()+[dict(action='blocked', at=CUTOFF)]]:
            with self.assertRaises(ValueError):
                audit(self.state, rows)
        self.fill.update(qty=2)
        with self.assertRaises(ValueError):
            audit(self.state, self.rows())

    def test_reserved(self):
        with self.assertRaises(ValueError):
            audit(dict(self.state, observed_until=CUTOFF), self.rows())
