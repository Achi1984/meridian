from datetime import datetime
import unittest

from btc_intermarket_paper import DAY, SIZE, START, VERSION, quote, run
from intermarket_context import NY, context, sessions


class IntermarketTest(unittest.TestCase):
    def test_calendar_cutoff(self):
        for day, hour, expected in ((6, 12, 4), (7, 16, 4), (7, 17, 7)):
            at = datetime(2026, 12, day, hour, tzinfo=NY).timestamp()
            self.assertEqual(sessions(at)[1].day, expected)

    def test_votes_ignore_incomplete_and_missing_session(self):
        at = START + 8*3600
        stamps = [datetime(2026, 12, d, 9, 30, tzinfo=NY).timestamp() for d in (3, 4, 7)]
        def chart(sym):
            prices = [100, 99 if sym=='UUP' else 101, 9]
            return dict(meta=dict(currency='USD', exchangeTimezoneName='America/New_York'),
                        timestamp=stamps, indicators=dict(adjclose=[dict(adjclose=prices)]))
        result = context(at, chart)
        self.assertEqual(result['votes'], [True, True, False])
        self.assertTrue(result['allow'])
        def missing(sym):
            if sym == 'GLD':
                raise ValueError('missing quote')
            return chart(sym)
        self.assertIsNone(context(at, missing)['allow'])

    def test_closed_bars_shared_quote_costs_and_retry(self):
        at = [START + 7*3600]
        def read(path, **params):
            t = at[0]
            if path == 'market/books':
                return [dict(ts=t*1000, bids=[[99, 20]], asks=[[100, 20]])]
            day = t//DAY*DAY
            return [[(day-i*DAY)*1000, 0, 0, 0, px, confirmed] for i,px,confirmed in
                    ((0, 15, '0'), (1, 200, '1'), (2, 100, '1'))]
        state = dict(version=VERSION, days={}, failures=[])
        def step(allow):
            run(state, read, now=lambda:at[0], get_context=lambda t:dict(allow=allow))
        step(False)
        step(True)
        p = state['days']['2026-12-06']
        self.assertFalse(p['context']['allow'])
        at[0] += DAY
        step(None)
        self.assertAlmostEqual(p['net'], SIZE/(100*1.0003*1.001)*99*.9997*.999-SIZE)
        self.assertEqual(state['summary']['pairedFilterNet'], 0)
        at[0] += DAY
        step(True)
        self.assertEqual(state['summary']['paired'], 1)
        self.assertEqual(state['summary']['closedContextUnknown'], 1)
        self.assertEqual(len(state['days']), 3)

    def test_old_book_and_unconfirmed_signal_unavailable(self):
        stale = lambda *a, **k:[dict(ts=1, bids=[[100, 3]], asks=[[101, 3]])]
        with self.assertRaises(ValueError):
            quote(stale, lambda:100, 99, lambda s:None)
        state = dict(version=VERSION, days={}, failures=[])
        run(state, lambda *a, **kw:[], now=lambda:START+7*3600)
        self.assertEqual(len(state['failures']), 1)
        self.assertEqual(state['days'], {})
