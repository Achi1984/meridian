import json
import unittest

from accounts import audit, report, MR_MAX_AGE


NOW = 1797878814
BRANCH = 'mr-paper-mr10'


def state():
    return dict(bot='MR10', paper=True, initial=1000, equity=1000, halt=False,
                start=NOW-800000, last=NOW, max_dd=0., peak=1000,
                closed=[], positions={}, used=[], source='50865346197', status='AI')


def envelope(s):
    raw = json.dumps(s)
    return dict(raw=raw, blob_sha=audit.blob_sha(raw))


def inspect(s, now=NOW*1000):
    return report({BRANCH:envelope(s)}, now)['accounts'][-1]


def position():
    return dict(symbol='FET', key='social:FET:1', side=1, at=NOW-700000, updated=NOW,
                due=NOW-95200, exit=NOW, entry=10., mark=10.02, qty=10.,
                gross=.2, cost=.16016, funding=.01, net=.04984, source='50865346197')


def closed():
    return dict(state(), closed=[position()], used=['social:FET:1'],
                equity=1000.04984, peak=1000.04984)


class AccountTest(unittest.TestCase):
    def test_fixed_manifest_and_missing_are_not_zero(self):
        r = report({BRANCH:envelope(state())}, NOW*1000)
        self.assertEqual(r['counts'], dict(fresh=1, missing=24))
        self.assertNotIn('total_net_usdt', r['accounts'][0])
        self.assertIn('no_closed_trades', r['accounts'][-1]['warnings'])
        with self.assertRaises(ValueError):
            report({'other':envelope(state())}, NOW*1000)

    def test_cost_funding_and_stress(self):
        row = inspect(closed())
        self.assertAlmostEqual(row['total_net_usdt'], .04984)
        self.assertAlmostEqual(row['return_pct'], .004984)
        self.assertAlmostEqual(row['stress_total_usdt'], -.11032)
        self.assertIn('profit_lost_under_stress', row['warnings'])

    def test_open_net_distinct_from_realized(self):
        s = closed()
        p = s['closed'].pop()
        del p['exit']
        p.update(at=NOW-100, due=NOW+604700, mark=9, gross=-10., cost=.152,
                 funding=0, net=-10.152)
        s.update(positions={'FET':p}, equity=989.848, peak=1000, max_dd=.010152)
        row = inspect(s)
        self.assertAlmostEqual(row['total_net_usdt'], -10.152)
        self.assertEqual(row['realized_net_usdt'], 0)
        self.assertAlmostEqual(row['max_drawdown_pct'], 1.0152)
        self.assertIn('includes_open_marks', row['warnings'])

    def test_short_signed_funding_and_credit(self):
        s = closed()
        s['closed'][0].update(side=-1, symbol='SUI', gross=-.2, net=-.35016)
        s.update(bot='MR07', equity=999.64984, peak=1000, max_dd=.00035016)
        row = report({'mr-paper-mr07':envelope(s)}, NOW*1000)['accounts'][-4]
        self.assertAlmostEqual(row['total_net_usdt'], -.35016)
        self.assertAlmostEqual(row['reported_funding_usdt'], .01)

    def test_bad_evidence_does_not_publish_profit(self):
        for k, v in [('bot','MR09'), ('paper',1), ('live', True), ('equity',1100),
                     ('last',NOW+1), ('used',[]), ('max_dd', -1)]:
            self.assertEqual(inspect(dict(closed(), **{k:v}))['health'], 'invalid')
        for k, v in [('side',True), ('funding',.02), ('cost',0), ('mark',11),
                     ('gross',.1), ('net',5), ('updated', NOW+1), ('source','unavailable')]:
            s = closed()
            s['closed'][0][k] = v
            self.assertNotIn('total_net_usdt', inspect(s))
        e = envelope(state())
        e['raw'] += ' '
        self.assertEqual(report({BRANCH:e}, NOW*1000)['counts']['invalid'], 1)

    def test_age_and_signal_gap_are_separate(self):
        at = NOW*1000+MR_MAX_AGE
        r = inspect(dict(state(), source='unavailable'), at)
        self.assertEqual(r['health'], 'fresh')
        self.assertIn('missing_signal_source', r['warnings'])
        self.assertEqual(inspect(state(), at+1)['health'], 'stale')
