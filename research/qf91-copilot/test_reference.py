import unittest

from reference import MIN, attribute


T = 1000 * 30 * MIN
ARMS = ('ALGO-120', 'ALGO-240', 'WLD')


def event(action, at, side=1, provisional=True):
    return dict(action=action, at=at, side=side, provisional=provisional)


def row(slot, events=None, start=1, source='run-1', gaps=()):
    arms = {}
    for arm in ARMS:
        arms[arm] = (dict(gap='missing') if arm in gaps else
                     dict(received=slot + start + 1, events=(events or {}).get(arm, [])))
    return dict(ms=slot, start=slot + start, source=source,
                kind='provisional_model', eligible_for_qf71=False, arms=arms)


def pub(arm, seen, *events):
    return dict(arm=arm, seen=seen, events=list(events))


class AttributionTest(unittest.TestCase):
    def test_overlap_repetition_and_late_publication_for_both_algo_arms(self):
        e = event('entry', T)
        x = event('exit', T + 15 * MIN)
        first = row(T, {arm: [e] for arm in ARMS[:2]})
        duplicate = row(T, {arm: [e] for arm in ARMS[:2]}, start=3, source='run-2')
        repeated = row(T + MIN, {arm: [e] for arm in ARMS[:2]}, source='run-2')
        later = row(T + 15 * MIN, {arm: [e, x] for arm in ARMS[:2]})
        publications = [pub(arm, T + 20 * MIN, e, x) for arm in ARMS[:2]]
        publications += [pub(arm, T + 21 * MIN, e, x) for arm in ARMS[:2]]
        result = attribute([later, duplicate, repeated, first], publications[::-1])
        self.assertEqual(len(result), 4)
        for arm in ARMS[:2]:
            records = {r['action']: r for r in result if r['arm'] == arm}
            self.assertEqual(records['entry']['model_seen'], T + 2)
            self.assertEqual(records['exit']['model_seen'], T + 15 * MIN + 2)
            self.assertEqual({r['publication_seen'] for r in records.values()}, {T + 20 * MIN})
            self.assertEqual({r['status'] for r in records.values()}, {'compatible'})

    def test_wld_reversal_and_same_candle_round_trip_are_distinct(self):
        exit_long = event('exit', T, 1)
        entry_short = event('entry', T, -1)
        exit_short = event('exit', T, -1)
        events = [exit_long, entry_short, exit_short]
        result = attribute([row(T, {'WLD': events})], [pub('WLD', T + MIN, *events)])
        self.assertEqual({(r['action'], r['side']) for r in result},
                         {('exit', 1), ('entry', -1), ('exit', -1)})
        self.assertTrue(all(r['status'] == 'compatible' for r in result))
        self.assertTrue(all(r['at'] == T and r['model_seen'] == T + 2 for r in result))

    def test_algo_exit_and_new_entry_at_same_bar(self):
        events = [event('exit', T), event('entry', T)]
        for arm in ARMS[:2]:
            with self.subTest(arm=arm):
                result = attribute([row(T, {arm: events})], [pub(arm, T + MIN, *events)])
                self.assertEqual({r['action'] for r in result}, {'entry', 'exit'})
                self.assertEqual(len(result), 2)
                self.assertTrue(all(r['at'] == T and r['status'] == 'compatible' for r in result))

    def test_missing_and_publication_first_are_not_backdated(self):
        e, x = event('entry', T), event('exit', T + 30 * MIN, -1)
        observations = [row(T, gaps=('WLD',)),
                        row(T, {'WLD': [e]}, start=3, source='later'),
                        row(T + MIN, {'WLD': [e]})]
        result = attribute(observations, [pub('WLD', T + 10, e),
                                          pub('WLD', T + 31 * MIN, x)])
        records = {r['action']: r for r in result}
        self.assertEqual((records['entry']['status'], records['entry']['model_seen'],
                          records['entry']['publication_seen']),
                         ('publication_first', T + MIN + 2, T + 10))
        self.assertEqual((records['exit']['status'], records['exit']['model_seen']),
                         ('publication_only', None))
        only = attribute([row(T, {'WLD': [e]})], [])
        self.assertEqual((only[0]['status'], only[0]['publication_seen']), ('model_only', None))

    def test_invalid_or_ambiguous_evidence_is_rejected(self):
        e = event('entry', T)
        for observations, publications in [
            ([row(T, {'WLD': [e, e]})], []),
            ([row(T)], [pub('WLD', T + MIN, e, e)]),
            ([row(T, {'WLD': [event('entry', T + 30 * MIN)]})], []),
            ([row(T)], [pub('WLD', T - 1, e)]),
            ([row(T, {'ALGO-120': [event('entry', T, -1)]})], []),
            ([row(T), row(T, {'WLD': [e]})], []),
        ]:
            with self.subTest(observations=observations, publications=publications):
                with self.assertRaises(ValueError):
                    attribute(observations, publications)


if __name__ == '__main__':
    unittest.main()
