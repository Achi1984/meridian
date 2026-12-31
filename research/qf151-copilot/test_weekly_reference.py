import unittest
from datetime import datetime, timedelta, timezone

from weekly_reference import ARMS, FORWARD, MINUTE, WEEK, weeks


def date(year, month, day):
    return datetime(year, month, day, tzinfo=timezone.utc)


def complete(begin, end):
    minutes = {begin + i * MINUTE for i in range((end - begin) // MINUTE)}
    return {arm: minutes.copy() for arm in ARMS}


class WeeklyReferenceTest(unittest.TestCase):
    def test_full_monday_weeks_and_half_open_boundaries(self):
        start = date(2027, 1, 4)
        result = weeks(start, start + 2 * WEEK, complete(start, start + 2 * WEEK),
                       [(start, 'paired'), (start + WEEK - MINUTE, 'paired'),
                        (start + WEEK, 'paired')])
        self.assertEqual([r['week_start'] for r in result], [start, start + WEEK])
        self.assertEqual([r['expected'] for r in result], [10080, 10080])
        self.assertEqual([r['pairs'] for r in result], [2, 1])
        self.assertTrue(all(r['full'] and not r['blocked'] for r in result))

    def test_missing_minutes_at_week_edges_block_only_their_weeks(self):
        start = date(2027, 1, 4)
        end = start + 2 * WEEK
        observed = complete(start, end)
        observed['WLD'].remove(start)
        observed['ALGO-120'].remove(start + WEEK)
        observed['ALGO-240'].remove(end - MINUTE)
        result = weeks(start, end, observed, [(start, 'paired'), (start + WEEK, 'paired')])
        self.assertEqual(result[0]['missing'], {'ALGO-120': 0, 'ALGO-240': 0, 'WLD': 1})
        self.assertEqual(result[1]['missing'], {'ALGO-120': 1, 'ALGO-240': 1, 'WLD': 0})
        self.assertEqual([r['blocked'] for r in result], [['missing_minutes']] * 2)

    def test_phase_cut_does_not_make_friday_a_full_week(self):
        start = date(2026, 12, 28)
        end = date(2027, 1, 11)
        result = weeks(start, end, complete(start, end),
                       [(FORWARD - MINUTE, 'paired'), (FORWARD, 'paired'),
                        (date(2027, 1, 4), 'paired')])
        self.assertEqual([(r['begin'], r['end'], r['phase'], r['full']) for r in result],
                         [(start, FORWARD, 'technical', False),
                          (FORWARD, date(2027, 1, 4), 'forward', False),
                          (date(2027, 1, 4), end, 'forward', True)])
        self.assertEqual([r['expected'] for r in result], [5760, 4320, 10080])
        self.assertEqual([r['blocked'] for r in result], [['partial_week'], ['partial_week'], []])
        self.assertEqual([r['pairs'] for r in result], [1, 1, 1])

    def test_partial_edges_and_empty_full_week_are_blocked(self):
        start = date(2027, 1, 4) + MINUTE
        end = date(2027, 1, 25) - MINUTE
        result = weeks(start, end, complete(start, end),
                       [(start, 'paired'), (end - MINUTE, 'paired')])
        self.assertEqual([r['full'] for r in result], [False, True, False])
        self.assertEqual([r['blocked'] for r in result],
                         [['partial_week'], ['no_strict_pairs'], ['partial_week']])
        self.assertEqual(result[1]['pairs'], 0)

    def test_missing_strict_pair_blocks_even_with_other_paired_warning(self):
        start = date(2027, 1, 4)
        end = start + WEEK
        result = weeks(start, end, complete(start, end),
                       [(start, 'no_book'), (start + MINUTE, 'paired')])[0]
        self.assertEqual((result['pairs'], result['failures']), (1, 1))
        self.assertEqual(result['blocked'], ['strict_pair_failure'])

    def test_absence_and_bad_inputs_fail_closed(self):
        start = date(2027, 1, 4)
        end = start + WEEK
        result = weeks(start, end, {a: set() for a in ARMS}, [])[0]
        self.assertEqual(result['blocked'], ['missing_minutes', 'no_strict_pairs'])
        self.assertEqual(set(result['missing'].values()), {10080})
        with self.assertRaises(ValueError):
            weeks(start.replace(tzinfo=None), end, complete(start, end), [])
        with self.assertRaises(ValueError):
            weeks(start, end, {'WLD': set()}, [])
        with self.assertRaises(ValueError):
            weeks(start, end, complete(start, end), [(end, 'paired')])
        bad = complete(start, end)
        bad['WLD'].add(start + timedelta(seconds=1))
        with self.assertRaises(ValueError):
            weeks(start, end, bad, [])

    def test_offset_is_normalized_to_utc(self):
        start = date(2027, 1, 4)
        offset = timezone(timedelta(hours=2))
        result = weeks(start.astimezone(offset), start + WEEK,
                       complete(start, start + WEEK),
                       [(start.astimezone(offset), 'paired')])[0]
        self.assertEqual((result['week_start'], result['pairs'], result['blocked']),
                         (start, 1, []))


if __name__ == '__main__':
    unittest.main()
