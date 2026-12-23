import unittest
from datetime import date, timedelta

from calc import run


def event(i=0, market='NQ', sign=1):
    bars = [(10000, 10000)] * 92
    bars[0] = (10000, 10000 + sign * 10)
    bars[1] = (5000, 10000)
    bars[2] = (10000, 10000)
    bars[62] = (10005, 10500)
    return dict(day=str(date(2022, 1, 2) + timedelta(weeks=i)), market=market,
                eth=sign * .02, high=True, rising=True, bars=bars)


class Calc(unittest.TestCase):
    def test_exact_threshold_delay_costs(self):
        for market, cost in [('NQ', 1.25), ('ES', 1.1)]:
            ledger, summary = run([event(market=market, sign=-1)])
            self.assertEqual(len(summary), 96)
            self.assertEqual(len(ledger), 6)
            for trade in ledger:
                expected = 5 if trade['strategy'] == 'reverse' else -5
                self.assertEqual(trade['minutes'], 1)
                self.assertEqual(trade['net_bp'], expected-cost)
                self.assertEqual(trade['stress_bp'], expected-2*cost)

    def test_controls(self):
        for changes, n in [({'eth': 0}, 0), ({'eth': .019}, 2),
                           ({'rising': False}, 4), ({'high': False}, 4)]:
            self.assertEqual(len(run([dict(event(), **changes)])[0]), n)

    def test_holes_and_exits(self):
        for t in (1, 5, 15, 30):
            e = event()
            e['bars'] = [(10000, 10010)] * (t + 62)
            e['bars'][t+61] = (10025, 10000)
            rows, summary = run([e])
            self.assertEqual(max(r['minutes'] for r in rows), t)
            self.assertEqual(max(r['gross_bp'] for r in rows), 25)
            e['bars'][1] = None
            rows, summary = run([e])
            self.assertFalse(rows)
            self.assertEqual(sum(r['missing'] for r in summary), 24)

    def test_split_and_trim(self):
        events = [event(i, sign=(-1)**i) for i in range(20)] + [event(160)]
        for e in events[:3]:
            e['bars'][62] = (10000 + (500 if e['eth'] > 0 else -500), 10000)
        _, summary = run(events)
        a, b = [r for r in summary if r['market'] == 'NQ' and r['minutes'] == 1
                and r['group'] == 'primary' and r['strategy'] == 'continue']
        self.assertEqual((a['long'], a['short']), (10, 10))
        self.assertGreater(a['stress_bp'], 0)
        self.assertAlmostEqual(a['trim_bp'], -5/17 - 2.5)
        self.assertEqual(a['status'], 'nonpositive')
        self.assertEqual(b['n'], 1)
        self.assertIsNone(b['trim_bp'])
        self.assertEqual(b['status'], 'too_small')

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            run([event(), event()])


if __name__ == '__main__':
    unittest.main()
