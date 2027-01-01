import unittest
from dataclasses import replace
from signals import Bar, trend, flush


class Signals(unittest.TestCase):
    def setUp(self):
        self.b = [Bar(i*14400, 100, 101, 99, 100, 10) for i in range(55)]
        self.b.append(Bar(55*14400, 100, 104, 99, 103, 10))
        self.params = dict(now=56*14400, reference=103, clock_error=0, rank=1,
                           funding8h=0, spread=.0001, clear=True, small_cap=False,
                           volume_usd=1e7)

    def test_quality(self):
        for bad in (dict(now=56*14400-1), dict(now=56*14400+91), dict(reference=104),
                    dict(clock_error=1), dict(rank=21), dict(spread=.0005),
                    dict(funding8h=.0006), dict(clear=None)):
            self.assertIsNone(trend(self.b, **(self.params | bad)))
        self.b[1] = self.b[0]
        self.assertIsNone(trend(self.b, **self.params))

    def test_trend(self):
        s = trend(self.b, **self.params)
        self.assertIsNone(s.fill(s.ts-1, 103))
        p = s.fill(s.ts, 103)
        self.assertAlmostEqual(p.stop, 98.7)
        p, exit_px = p.advance(Bar(p.ts, 103, 104, 98.9, 100, 10))
        self.assertIsNone(exit_px)
        self.assertEqual(p.stop, 98.9)
        self.assertEqual(p.advance(Bar(p.ts, 97, 98, 96, 97, 10))[1], 97)

    def test_short(self):
        self.b[-1] = Bar(55*14400, 100, 101, 96, 97, 10)
        self.params.update(reference=97)
        s = trend(self.b, **self.params)
        self.assertEqual((s.side, s.size_factor), (-1, .5))
        self.params.update(small_cap=True)
        self.assertIsNone(trend(self.b, **self.params))

    def test_flush(self):
        b = [Bar(i*3600, 100, 101, 99, 100, 10, 100) for i in range(21)]
        b += [Bar(21*3600, 100, 101, 90, 91, 40, 95),
              Bar(22*3600, 91, 93, 91, 92, 10), Bar(23*3600, 92, 95, 92, 94, 10)]
        args = dict(now=86400, reference=94, clock_error=0, news="CLEAN", news_ts=22*3600)
        s = flush(b, **args)
        self.assertIsNone(s.fill(86400, 100))
        p = s.fill(86400, 94)
        self.assertEqual(p.advance(Bar(p.ts, 94, 101, 89, 94, 10))[1], 89.5)
        for i in range(12):
            p, px = p.advance(Bar(p.ts, 94, 95, 93, 94, 10))
            self.assertEqual(px, 94 if i == 11 else None)
        self.assertIsNone(flush(b, **(args | dict(news="UNSURE"))))
        self.assertIsNone(flush(b, **(args | dict(news_ts=22*3600+601))))
        b[21] = replace(b[21], oi=96)
        self.assertIsNone(flush(b, **args))
