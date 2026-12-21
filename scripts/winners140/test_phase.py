import json
import unittest
from phase import select, audit, BEAR, BULL, SWITCH, VERSIONS

DAY = 1797811200000
NOW = DAY + audit.HOUR


def receipt(direction='bear', **override):
    b = dict(day=DAY, asof='2026-12-20', fetched=NOW, phase=direction,
             count=41, raw=direction, btc_phase=direction, alt_phase=direction)
    b.update(override)
    raw = json.dumps(b)
    return dict(raw=raw, blob_sha=audit.blob_sha(raw))


def account(branch=BEAR, **override):
    row = dict(branch=branch, version=VERSIONS[branch], role='paper', health='fresh',
               observed_ms=NOW, closed=30, total_net_usdt=12, realized_net_usdt=9,
               stress_total_usdt=3, max_drawdown_pct=2, signal_source='123')
    row.update(override)
    return row


class PhaseTest(unittest.TestCase):
    def test_only_confirmed_side(self):
        rows = [account(b) for b in (BULL, BEAR, SWITCH)]
        for direction, branch in [('bear', BEAR), ('bull', BULL)]:
            result = select(receipt(direction), rows, NOW)
            self.assertEqual(result['selected'], [branch])
            self.assertEqual(result['status'], 'observe')
            self.assertIn(SWITCH, result['checks'])
        neutral = select(receipt('neutral', raw='bull'), rows, NOW)
        self.assertEqual(neutral['status'], 'neutral')
        self.assertFalse(neutral['candidates'])

    def test_no_lookahead_and_coverage(self):
        for fields in (dict(fetched=NOW+1), dict(day=DAY-audit.DAY),
                       dict(asof='2026-12-21'), dict(count=24), dict(raw='bull'),
                       dict(btc_phase='neutral'), dict(phase='unknown')):
            with self.subTest(fields=fields):
                self.assertEqual(select(receipt(**fields), [account()], NOW)['status'],
                                 'unavailable')
        self.assertEqual(select(receipt(), [], NOW+30*audit.HOUR+1)['status'], 'unavailable')

    def test_numeric_source_with_failed_signal_gate(self):
        for status in ('Kalender unvollständig','Kalender veraltet','Keine aktuelle Bärenphase',
                       'Älterer Forschungsstand','Quelle fehlt'):
            self.assertFalse(select(receipt(),[account(source_status=status)],NOW)['selected'])

    def test_bad_receipt(self):
        bad = receipt()
        bad['raw'] += ' '
        for item in (None, {}, bad):
            self.assertEqual(select(item, [account()], NOW)['phase'], 'unknown')

    def test_no_selection_on_limited_evidence(self):
        for fields in (dict(health='warmup'), dict(health='stale'), dict(closed=29),
                       dict(observed_ms=NOW+1), dict(realized_net_usdt=0),
                       dict(stress_total_usdt=None), dict(stress_total_usdt=-1),
                       dict(stress_total_usdt=15), dict(total_net_usdt=0),
                       dict(max_drawdown_pct=15), dict(risk_status='daily'),
                       dict(signal_source='unavailable'), dict(role='forward')):
            with self.subTest(fields=fields):
                r = select(receipt(), [account(**fields), account(SWITCH)], NOW)
                self.assertEqual(r['status'], 'insufficient')
                self.assertEqual(r['selected'], [])

    def test_duplicate_or_missing_account(self):
        for rows in ([], [account(), account()]):
            self.assertEqual(select(receipt(), rows, NOW)['selected'], [])
