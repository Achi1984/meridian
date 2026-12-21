import json
from unittest import TestCase

from launch97 import BAR, START, initial, check, portfolio


def feed(market, first, end):
    bars = [dict(time=t, open=100., high=100., low=100., close=100., volume=1.)
            for t in range(first, end, BAR)]
    if market[:3] in ('ENA', 'LTC') and first < START <= end:
        bars[(START-first)//BAR-1].update(high=103., low=98., close=99.,
                                         volume=3. if market[:3]=='ENA' else 2.)
    return bars, {t:.001 for t in range(first, end, 32*BAR)}, 1., 8


class CorrPortfolio(TestCase):
    def test_isolation(self):
        check(initial())
        for wrong in (dict(version='V12.92'), dict(live=True), dict(role='forward'),
                      dict(mode='fixed'), dict(start=START-BAR), dict(minutes=240),
                      dict(cash=4999), dict(initial=1000), dict(comparisons={})):
            with self.assertRaises(ValueError):
                check(dict(initial(), **wrong))

    def test_warmup_and_replay(self):
        s, ev = portfolio(initial(), START-BAR, feed)
        self.assertEqual((s['status'], s['next'], ev), ('warmup', START, []))
        held, opened = portfolio(s, START+BAR, feed)
        self.assertEqual(list(held['positions']), ['ENA'])
        self.assertEqual((opened[1]['coin'], opened[1]['reason']), ('LTC', 'corr'))
        self.assertEqual(held['blocked'], 1)
        self.assertAlmostEqual(held['cash'], 3999.30)
        stop = START+33*BAR
        settled, exits = portfolio(json.loads(json.dumps(held)), stop, feed)
        self.assertEqual((settled, opened+exits), portfolio(initial(), stop, feed))
        self.assertEqual(exits[0]['exit_time'], START+32*BAR)
        self.assertAlmostEqual(settled['funding'], 1.)
        self.assertAlmostEqual(settled['net'], -2.40)
        self.assertAlmostEqual(settled['equity_stress'], 4996.20)
        self.assertEqual(portfolio(settled, stop, feed), (settled, []))

    def test_bad_coverage_or_revision(self):
        s, _ = portfolio(initial(), START+BAR, feed)
        for end in (START, START+1):
            with self.assertRaises(ValueError):
                portfolio(s, end, feed)
        for fault in ('gap','revision'):
            def bad(*args):
                bars, rates, tick, hours = feed(*args)
                if fault == 'gap':
                    rates.pop(min(rates))
                else:
                    bars[-2]['high'] = 101.
                return bars, rates, tick, hours
            with self.assertRaises(ValueError):
                portfolio(s, START+2*BAR, bad)
