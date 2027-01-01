import sys
import unittest
from pathlib import Path

from reference import FORWARD, reference, week_start

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'qf131'))
from portfolio131 import first_warnings, impact


MIN = 60000
COVERED = dict(technical=True, forward=True)


def warning(arm='WLD', start=FORWARD-60*MIN, bar=FORWARD-MIN,
            received=None, status='paired', delta=2, provisional=True):
    return dict(arm=arm, start=start, bar=bar, received=bar+1 if received is None else received,
                provisional=provisional, pair_status=status, delta=delta)


def qf131_event(w):
    row = dict(status=w['pair_status'])
    if w['pair_status'] == 'paired':
        row.update(net_delta=w['delta'], early_net=w['delta'], late_net=0,
                   missed_profit=0, loss_avoided=0)
    return dict(arm=w['arm'], bar=w['bar'], model_seen=w['received'],
                provisional=w['provisional'], position_side=1, position_start=w['start'],
                reserved=10, windows={'journal': {'strict': row}})


class FirstWarningReference(unittest.TestCase):
    def test_year_boundary_locks_before_phase_split(self):
        first = warning()
        later = warning(bar=FORWARD+MIN, delta=99)
        other_arm = warning(arm='ALGO-120', bar=FORWARD+MIN, delta=-3)
        other_position = warning(start=FORWARD, bar=FORWARD+2*MIN, delta=4)
        result = reference([later, other_position, other_arm, first], COVERED)
        self.assertEqual([(w['arm'], w['start'], w['phase']) for w in result['selected']],
                         [('WLD', first['start'], 'technical'),
                          ('ALGO-120', other_arm['start'], 'forward'),
                          ('WLD', FORWARD, 'forward')])
        self.assertEqual(result['phases']['technical']['complete_delta'], 2)
        self.assertEqual(result['phases']['forward']['complete_delta'], 1)

    def test_utc_week_starts_monday_across_year(self):
        self.assertEqual(week_start(FORWARD-MIN), '2026-12-28')
        self.assertEqual(week_start(FORWARD), '2026-12-28')
        self.assertEqual(week_start(FORWARD+3*24*60*MIN-MIN), '2026-12-28')
        self.assertEqual(week_start(FORWARD+3*24*60*MIN), '2027-01-04')
        result = reference([warning(bar=FORWARD-MIN, received=FORWARD+1)], COVERED)
        self.assertEqual((result['selected'][0]['phase'], result['selected'][0]['week']),
                         ('technical', '2026-12-28'))

    def test_first_missing_pair_blocks_without_replacement(self):
        first = warning(status='no_book', delta=None)
        later = warning(bar=FORWARD+MIN, delta=50)
        result = reference([later, first], COVERED)
        self.assertEqual(result['phases']['technical'],
                         dict(selected=1, paired=0, failures={'no_book': 1},
                              paired_delta=None, complete_delta=None))
        self.assertEqual(result['phases']['forward']['selected'], 0)

    def test_partial_coverage_and_partial_pairs_never_estimate(self):
        rows = [warning(), warning(arm='ALGO-120', status='pending', delta=None)]
        phase = reference(rows, COVERED)['phases']['technical']
        self.assertEqual((phase['paired_delta'], phase['complete_delta'], phase['failures']),
                         (2, None, {'pending': 1}))
        phase = reference([rows[0]], dict(technical=False, forward=True))['phases']['technical']
        self.assertEqual((phase['paired_delta'], phase['complete_delta']), (2, None))
        self.assertIsNone(reference([], COVERED)['phases']['technical']['complete_delta'])

    def test_no_budget_is_explicit_failure_not_silent_exclusion(self):
        rows = [warning(), warning(arm='ALGO-120', status='no_budget', delta=None)]
        phase = reference(rows, COVERED)['phases']['technical']
        self.assertEqual((phase['selected'], phase['paired'], phase['failures']),
                         (2, 1, {'no_budget': 1}))
        self.assertIsNone(phase['complete_delta'])

    def test_old_position_with_first_warning_after_new_year(self):
        first = warning(bar=FORWARD+MIN)
        selected, = reference([first], COVERED)['selected']
        self.assertLess(selected['start'], FORWARD)
        self.assertEqual((selected['phase'], selected['week']), ('forward', '2026-12-28'))

    def test_non_provisional_does_not_lock(self):
        ignored = warning(provisional=False)
        first = warning(bar=FORWARD+MIN)
        self.assertEqual(reference([ignored, first], COVERED)['selected'][0]['bar'], first['bar'])

    def test_against_qf131_selection_and_strict_impact(self):
        rows = [warning(status='no_book', delta=None),
                warning(bar=FORWARD+MIN, delta=100),
                warning(arm='ALGO-120', delta=-3)]
        events = [qf131_event(w) for w in rows]
        positions = {(w['arm'], w['start']): dict(side=1) for w in rows}
        sizes = {key: 10 for key in positions}
        first_warnings(events, positions, sizes)
        result = impact(events, True, 'journal', 'strict')
        expected = reference(rows, COVERED)['phases']['technical']
        self.assertEqual([e['selection'] for e in events], ['first', 'repeat', 'first'])
        self.assertEqual((result['paired'], result['paired_delta'], result['complete_delta']),
                         (expected['paired'], expected['paired_delta'], expected['complete_delta']))
        self.assertEqual(result['outcomes'], {'no_book': 1, 'paired': 1})

    def test_reject_ambiguous_or_invalid_inputs(self):
        first = warning()
        for rows in ([first, dict(first)], [warning(status='no_book', delta=1)],
                     [warning(received=FORWARD-2*MIN)], [warning(delta=float('nan'))]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                reference(rows, COVERED)
        with self.assertRaises(ValueError):
            reference([], {'technical': True})
        with self.assertRaises(ValueError):
            week_start(True)


if __name__ == '__main__':
    unittest.main()
