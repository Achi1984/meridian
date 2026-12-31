import hashlib
import unittest
from tempfile import TemporaryDirectory
from gaps import ARMS, MIN, WEEK, Path, grid, runs, collect, weeks, label, zipfile

T = 1799020800000


def row(t, source='a'):
    return dict(ms=t, start=t+1, source=source, kind='provisional_model',
                eligible_for_qf71=False, arms={a: dict(received=t+3, mark_ms=t+2) for a in ARMS})


class Test(unittest.TestCase):
    def test_edges(self):
        self.assertEqual(runs([False, True, False, False, True, False]),
                         dict(leading=1, trailing=1, internal=2, series=3, longest=2, observed=2))

    def test_empty(self):
        d, _ = grid([], [], T, T+2*MIN)
        self.assertEqual(d['common']['leading'], 2)
        self.assertEqual(d['common']['trailing'], 0)

    def test_first_wins(self):
        a,b = row(T), row(T,'b')
        a['arms']['WLD'] = {'gap': True}
        d, c = grid([b,a], [], T, T+MIN)
        self.assertEqual(c, [False])
        self.assertEqual(d['duplicates'], 1)
        self.assertEqual(d['arms']['WLD']['counts'], {'explicit': 1})
        self.assertEqual(d['arms']['ALGO-120']['observed'], 1)

    def test_clock(self):
        a = row(T)
        a['arms']['WLD']['received'] = T+MIN
        d, _ = grid([a], [], T, T+MIN)
        self.assertIsNone(d['coverage'])
        self.assertEqual(d['arms']['WLD']['counts'], {'bad_clock': 1})

    def test_conflict(self):
        a = row(T)
        a['arms']['WLD'] = {'gap': True}
        with self.assertRaises(ValueError):
            grid([a,row(T)], [], T, T+MIN)

    def test_end_excluded(self):
        _, c = grid([row(T+MIN)], [], T, T+MIN)
        self.assertEqual(c, [False])

    def test_book_at_receipt(self):
        book = dict(ms=T, obs={'WLD:book':dict(request=T+3)})
        d, _ = grid([row(T)], [book], T, T+MIN)
        self.assertEqual(d['book_requests']['WLD'], {'only_before_or_at_receipt': 1})

    def test_full_week(self):
        p = dict(weeks={label(T):dict(pairs=1)}, portfolio_delta=0)
        c = [True]*10080
        self.assertEqual(weeks(T,T+WEEK,c,p,True)[label(T)]['blocked'], [])
        c[-1] = False
        self.assertEqual(weeks(T,T+WEEK,c,p,False)[label(T)]['blocked'],
                         ['missing_minutes', 'coverage_mismatch'])

    def test_partial(self):
        p = dict(weeks={label(T):dict(pairs=0)}, portfolio_delta=None)
        self.assertEqual(weeks(T,T+MIN,[True],p,True)[label(T)]['blocked'],
                         ['partial', 'no_strict_pairs', 'incomplete_portfolio'])

    def test_source(self):
        with TemporaryDirectory() as d:
            f = Path(d)/'qf81-123-1.zip'
            with zipfile.ZipFile(f,'w') as z:
                z.writestr('shadow.jsonl','{"source":"999-1","ms":0}')
            for h in ('bad', hashlib.sha256(f.read_bytes()).hexdigest()):
                with self.assertRaises(ValueError):
                    collect(Path(d), {f.name:h}, T,T+MIN)

    def test_rerun(self):
        with self.assertRaises(ValueError):
            collect(Path('.'), {'qf71-123-2.zip':'abc'}, T,T+MIN)

    def test_long_replay(self):
        import json
        from replay151 import replay
        with TemporaryDirectory() as d:
            f = Path(d)/'journal.json'
            f.write_text(json.dumps(dict(trades=[],opens={},pins={},boundaries={},
                                         begin=T-WEEK,end=T+2*WEEK)))
            pins = dict(journal=hashlib.sha256(f.read_bytes()).hexdigest(),original={})
            result = replay(f, Path(d), pins)
            self.assertEqual(set(result), {'technical','forward'})
            self.assertIsNone(result['forward']['stability'])
            self.assertIn('partial', result['technical']['weeks'][label(T-WEEK)]['blocked'])
            self.assertEqual(result['forward']['weeks'][label(T)]['longest'], 10080)

    def test_strict_failure_at_week_boundary(self):
        p = dict(weeks={label(t):dict(pairs=1) for t in (T,T+WEEK)}, portfolio_delta=None)
        events = [dict(bar=T+WEEK, selection='first', windows={'journal':{'strict':{'status':'no_book'}}})]
        result = weeks(T,T+2*WEEK,[True]*20160,p,True,events)
        self.assertEqual(result[label(T)]['failures'], {})
        self.assertEqual(result[label(T+WEEK)]['failures'], {'no_book':1})
