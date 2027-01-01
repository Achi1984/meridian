import unittest
from stability import ARMS, MINUTE, WEEK, FORWARD, monday, report, stability

START = monday(FORWARD) + WEEK


def sample():
    events = []
    for i, delta in enumerate([3, -1]):
        t = START + i * WEEK
        row = dict(status='paired', net_delta=delta)
        events.append(dict(arm='WLD', bar=t, phase='forward', provisional=True,
                           candidate_start=t-MINUTE, model_seen=t+1, selection='first',
                           windows={'journal': {'strict': row}}))
    n = 2 * WEEK // MINUTE
    strict = dict(paired=2, outcomes={'paired': 2}, complete_delta=2)
    s = dict(begin=START, end=START+2*WEEK, selection={'first': 2},
             coverage={a: dict(expected=n, observed=n) for a in ARMS},
             unresolved={}, portfolio_delta=2, windows={'journal': {'strict': strict}})
    return dict(exits=events, portfolio={'forward': s}, closed_days={})


class Test(unittest.TestCase):
    def setUp(self):
        self.a = sample()
        self.s = self.a['portfolio']['forward']

    def result(self):
        return report(self.a)['portfolio']['forward']

    def test_flip(self):
        r = self.result()['stability']
        self.assertEqual(list(r['without_week'].values()), [-1, 3])
        self.assertFalse(r['sign_preserved'])
        self.assertEqual(r['largest_absolute_share'], .75)

    def test_zero(self):
        self.assertIsNone(stability({'a': 0, 'b': 0})['largest_absolute_share'])
        self.assertFalse(stability({'a': 1, 'b': 0})['sign_preserved'])

    def test_missing(self):
        self.assertIsNone(stability({'a': 1, 'b': None}))
        self.assertIsNone(stability({'a': 1}))

    def test_monday(self):
        self.assertEqual(monday(START-1), START-WEEK)
        self.assertEqual(monday(START), START)

    def test_gap(self):
        self.s['coverage']['ALGO-120']['observed'] -= 1
        self.assertIsNone(self.result()['portfolio_delta'])
        self.assertIsNone(self.result()['stability'])

    def test_unresolved(self):
        self.s['unresolved'] = {'pending': 1}
        self.assertIsNone(self.result()['portfolio_delta'])

    def test_missing_price(self):
        self.a['exits'][0]['windows']['journal']['strict'] = {'status': 'no_book'}
        self.s['windows']['journal']['strict'].update(paired=1, outcomes={'no_book': 1,'paired': 1})
        self.assertIsNone(self.result()['stability'])

    def test_repeat_across_phases(self):
        e = self.a['exits'][0]
        e['candidate_start'] = FORWARD - WEEK
        self.a['exits'].append(dict(e, phase='technical', bar=FORWARD-MINUTE,
                                    model_seen=FORWARD-1, selection='unresolved'))
        with self.assertRaises(ValueError):
            self.result()

    def test_mismatch(self):
        self.s['portfolio_delta'] = 1
        with self.assertRaises(ValueError):
            self.result()

    def test_invalid(self):
        for x in (True, float('nan'), float('inf')):
            with self.assertRaises(ValueError):
                stability({'a': 1, 'b': x})

    def test_empty_week(self):
        self.s['end'] += WEEK
        for c in self.s['coverage'].values():
            c.update(expected=30240, observed=30240)
        self.assertIsNone(self.result()['stability'])

    def test_partial(self):
        self.s['end'] -= MINUTE
        for c in self.s['coverage'].values():
            c.update(expected=20159, observed=20159)
        self.assertIsNone(self.result()['stability'])
