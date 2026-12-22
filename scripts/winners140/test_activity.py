import json
import unittest

from accounts import audit, report
from activity import analyze, render

T = 1797811200000
B = 'v12-maker108'


def packed(state):
    raw = json.dumps(state)
    return dict(raw=raw,blob_sha=audit.blob_sha(raw))


def maker(**updates):
    state = dict(version='V12.103', role='paper', live=False, initial=5000, mode='maker',
                 status='observing', equity=5000, net=0, realized=0, closed=0, positions={},
                 pending={}, coverage=dict(available=['BTC'],unavailable=[],incomplete=[]),
                 start=T-audit.DAY, observed_until=T)
    state.update(updates)
    return {B:packed(state)}


def mr(status):
    state = dict(bot='MR07', paper=True, initial=1000, equity=1000, halt=False,
                 start=T//1000, last=T//1000, max_dd=0., peak=1000,
                 closed=[], positions={}, used=[], source='123', status=status,
                 calendar={'coin':dict(day=(T+8*audit.DAY)//1000)})
    return {'mr-paper-mr07':packed(state)}


def snapshot(bundle, now=T):
    return analyze(bundle,report(bundle,now)['accounts'],now)


def first(bundle):
    return next(r for r in snapshot(bundle)['rows'] if r['health']=='fresh')


class ActivityTest(unittest.TestCase):
    def test_entries_exclude_pending_and_first_partial_day(self):
        r=first(maker(closed=2,positions={'A':{}},pending={'B':{}}))
        self.assertEqual((r['entries'],r['entries_per_day']), (3,3.0))
        self.assertIsNone(first(maker(start=T-audit.DAY+1))['entries_per_day'])
        self.assertIsNone(first(maker(start=T))['entries_per_day'])

    def test_block_gap_expiry_are_distinct(self):
        r=snapshot(maker(blocked=4,missed=2))
        self.assertEqual((r['blocked_accounts'],r['missed_accounts']), (1,1))
        self.assertEqual(first(maker(missed=2))['reason'],'gap')
        self.assertEqual(first(maker(blocked=1))['reason'],'blocked')
        self.assertEqual(first(maker(expired=2))['reason'],'expired')
        self.assertIsNone(first(maker())['missed'])
        self.assertIsNone(first(maker())['blocked'])
        self.assertEqual(first(maker())['reason'],'unknown')

    def test_missing_stale_and_prestart_are_not_zero(self):
        for result in (snapshot({}),snapshot(maker(),T+audit.HOUR+1),
                       snapshot(maker(start=T+audit.DAY,observed_until=0,status='warmup'))):
            self.assertEqual(result['zero_entries'],0)
            self.assertTrue(all(x['entries'] is None for x in result['rows']))
        self.assertIn('Start 22.12.2026',render(result))

    def test_mr_calendar_preview_requires_fresh_source(self):
        r=first(mr('Kein passender Termin'))
        self.assertIn('22.12.2026',r['detail'])
        self.assertEqual(first(mr('Kalender veraltet'))['reason'],'signal_gap')
        self.assertEqual(first(mr('Freigabefenster · ETH Liquidität'))['reason'],'liquidity')
        self.assertNotIn('<bad>', first(mr('<bad> · kein bestätigtes Autorensignal'))['detail'])

    def test_source_mismatch_is_not_counted(self):
        result=analyze(maker(blocked=123),report(maker(),T)['accounts'],T)
        self.assertEqual(result['fresh'],0)
        self.assertEqual(result['blocked_accounts'],0)
