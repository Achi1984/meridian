import unittest
from tempfile import TemporaryDirectory
from audit import assess, register, Trade
from desk import Desk, Request
from signals import Bar, trend


class Audit(unittest.TestCase):
    def test_many_attempts(self):
        with TemporaryDirectory() as folder:
            for i in range(101):
                register(folder, str(i), 'fixture', 'rule', 'cost', 'data')
            with self.assertRaises(FileExistsError):
                register(folder, '0', 'fixture', 'rule', 'cost', 'data')

    def test_review(self):
        rows = [Trade(str(i%2), i*172800, i*172800+60, .2, .04, -.01)
                for i in range(210)]
        def run(n, **kwargs):
            options = dict(paper_days=30, paper_trades=60, violations=0,
                           independent=True, drills=True) | kwargs
            return assess(rows[:10], rows[10:], [0]*1000, n, **options)
        self.assertEqual(run(1), 'REVIEW_ONLY')
        self.assertEqual(run(100), 'MULTIPLE_TESTS')
        self.assertEqual(run(1, paper_days=29), 'PAPER')
        self.assertEqual(run(1, independent=False), 'DATA')
        rows[10] = rows[0]
        self.assertEqual(run(1), 'OVERLAP')

    def test_unknown(self):
        desk = Desk()
        self.assertEqual(desk.event(('unexpected',), 0), 'unknown_position')
        self.assertTrue(desk.paused)

    def test_chain(self):
        bars = [Bar(i*14400, 100, 101, 99, 100, 10) for i in range(55)]
        bars.append(Bar(55*14400, 100, 104, 99, 103, 10))
        s = trend(bars, now=56*14400, reference=103, clock_error=0, rank=2,
                  funding8h=0, spread=.0001, clear=True, small_cap=False, volume_usd=1e8)
        p = s.fill(s.ts, 103)
        desk = Desk()
        r = Request('TEST', s.side, s.ts, 103, p.stop, .0001, .01,
                    factor=s.size_factor, healthy=True)
        self.assertEqual(desk.submit(r), 'OK')
        key = ('trend', 'TEST', 1, s.ts)
        desk.event(key, s.ts, desk.orders[key]['qty'], protected=True)
        p, price = p.advance(Bar(s.ts, 103, 104, 98, 99, 10))
        self.assertAlmostEqual(price, 98.7)
        self.assertEqual(desk.event(key, s.ts+14400, closed=True), 'closed')
