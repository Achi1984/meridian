import unittest
from datetime import datetime, date, timezone
from regime import signals, step, group, label, DAY, END
from math import sqrt


class TestRegime(unittest.TestCase):
    def setUp(self):
        self.d = date(2024, 1, 1)
        self.btc = {self.d-i*DAY: 100. for i in range(-2, 201)}

    def test_calendar(self):
        del self.btc[self.d-82*DAY]
        with self.assertRaises(ValueError):
            signals(self.btc, self.d, self.d)

    def test_lock(self):
        for d in (END+DAY, date(2027, 1, 1)):
            with self.assertRaises(ValueError):
                signals(self.btc, self.d, d)
        with self.assertRaises(ValueError):
            list(group([dict(exit_ms=1798761600000, base='algo', pnl='0')]))

    def test_thresholds(self):
        self.assertEqual(label([100.]*198+[98., 102.]), 'flat')
        self.assertEqual(label([100.]*198+[102., 98.]), 'flat')
        with self.assertRaises(ValueError):
            label([100.]*199+[float('nan')])

    def test_no_lookahead(self):
        d = self.d
        self.btc[d] = 180.
        self.btc[d+DAY] = 50.
        r = list(signals(self.btc, d, d+2*DAY).values())
        self.assertEqual([x['phase'] for x in r], ['flat', 'bull', 'bear'])
        self.assertEqual([x['weight'] for x in r], [.75, 1., .75])
        self.assertEqual(r[0]['vol_cap'], 1.)
        # one shock in 63 daily returns, independent closed form
        self.assertAlmostEqual(r[1]['vol_cap'], .1/(.8*sqrt(365/63)))

    def test_steps(self):
        x = 1.
        for phase, expected in zip(['bear']*4+['bull']*4, [.75,.5,.25,.25,.5,.75,1,1]):
            x = step(x, phase)
            self.assertEqual(x, expected)

    def test_factors(self):
        d = self.d
        for stamp, value in [(datetime(2023,12,31,23), True), (datetime(2024,1,1), None)]:
            aux = {d-DAY: (stamp.replace(tzinfo=timezone.utc), .25, .6, -.01, -.02)}
            x = signals(self.btc, d, d, aux)[d]
            self.assertIs(x['both_down'], value)
            self.assertEqual(x['weight'], .75)

    def test_books(self):
        rows = [dict(base=k, exit_ms=1704067200000, pnl='1.25')
                for k in ('183','algo','183_half')]
        out = list(group(rows, signals(self.btc, self.d, self.d)))
        self.assertEqual(len(out), 2)
        self.assertEqual(out[0], ('183','flat',1,1.25,0,0))
