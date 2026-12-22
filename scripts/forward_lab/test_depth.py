import unittest
from depth import BAR, load_case, orders, validate


class DepthTests(unittest.TestCase):
    def test_rounding_and_offsets(self):
        for coin in ('ETH', 'SOL'):
            case = load_case(coin)
            self.assertEqual(len(orders(case)), 6)
            rows = orders(dict(case, close=10.015, tick=.01))
            self.assertEqual([r['limit'] for r in rows], [10.02]*3+[10.01]*3)
            self.assertEqual([r['delay_ms'] for r in rows], [100, 1000, 2000]*2)

    def test_reject_bad_inputs(self):
        c = load_case('ETH')
        for change in (dict(volume=0), dict(volume=float('nan')), dict(at=c['at']+1),
                       dict(previous_at=c['at'])):
            with self.assertRaises(ValueError):
                orders(dict(c, **change))

    def test_archive_boundary(self):
        q = orders(load_case('ETH'))[0]
        at = q['at']
        r = dict(q, status='passive_trade_through', bid=1529, ask=1530,
                 book_ms=at, through_ms=at+101, through_price=1531)
        validate([q], [r])
        for bad in (dict(through_ms=at+100), dict(through_ms=at+BAR), dict(volume=1),
                    dict(through_price=q['limit']), dict(book_ms=at+101), dict(bid=1532)):
            with self.assertRaises(ValueError):
                validate([q], [dict(r, **bad)])
