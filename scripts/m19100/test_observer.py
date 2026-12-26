import json
import unittest
from unittest.mock import patch

import main
from test_execution import T, M, NAMES, LOCK


class Observer(unittest.TestCase):
    def run_sample(self):
        now = T + 7*M
        state = dict(last=T+5*M, schema='ALGO-199.1', paused=False, signals=[],
                     accounts={n: dict(trades=[], position=None, cash=1000) for n in NAMES},
                     market=dict(t=T, quote_ms=T+5*M-500, bid=1, ask=1.01, errors=[], signal=False))
        row = dict(active=True, version=1, ledger='`' * 3 + 'json\n' + json.dumps(state) + '\n' + '`'*3)
        with patch('main.clock', return_value=now), patch('main.collect',return_value={}), \
                patch('main.sql',side_effect=[[row], [], []]) as sql:
            main.observe(now)
            self.assertEqual(sql.call_count, 3)
            args = sql.call_args.args
            self.assertTrue(args[0].startswith('INSERT INTO public.algo_observations'))
            return json.loads(args[-1])

    def test_empty(self):
        r = self.run_sample()
        self.assertEqual(r['comparison_version'], 'M19.101')
        self.assertEqual(r['quality_version'], 'M19.103')
        for n in NAMES:
            self.assertIsNone(r['comparison'][n]['quote_totals'])

    def test_fallback(self):
        with patch('main.analyze', side_effect=ValueError):
            r = self.run_sample()
            self.assertIn('comparison', r)
            self.assertNotIn('comparison_version', r)
            self.assertEqual(r['horizon_error'], 'ValueError')

    def test_lock(self):
        with patch('main.clock', return_value=LOCK), patch('main.sql') as sql:
            with self.assertRaises(ValueError):
                main.observe(LOCK)
            sql.assert_not_called()

    def test_completed_exit(self):
        from test_horizon import scenario
        from quality import enrich
        from horizon import analyze
        st, data, p = scenario()
        book = dict(last=p['exit'], quote=p['exit']-200, bid=1.021, ask=1.023)
        for books in ([book], []):
            result = analyze(st, data, st['last'])
            enrich(result, st, books, st['last'])
            a = result['Adaptive']
            self.assertEqual(a['quote_pairs'], len(books))
            if books:
                self.assertAlmostEqual(a['quote_totals']['move_usdt'], -7.2)
                self.assertAlmostEqual(a['quote_totals']['depth_usdt'], -.9)
                self.assertAlmostEqual(a['quote_totals']['spread_usdt'], -.9)
            else:
                self.assertIsNone(a['quote_totals'])
            self.assertAlmostEqual(a['exit_totals']['execution_residual_usdt'], -9)
