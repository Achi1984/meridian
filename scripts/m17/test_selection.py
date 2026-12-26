import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from selection import screen, paper_gate
from study import run
from risk import Gate
from test_risk import T, S

V = T.strategy
W = dict(start='2025-01-01', end='2025-07-01', days=181, policy_version=V,
         net=.2, benchmark=.1, dd=.05, benchmark_dd=.15, benchmark_id='hold')
E = dict(version=V, independent_review=True, paper_matched=True, untouched=True,
         costs_verified=True, t=3.1, holm=.04, dsr=.97, stress=.04, ex_top=.01,
         start=W['start'], end=W['end'], benchmark_id='hold')


class Selection(unittest.TestCase):
    def test_strict_boundaries(self):
        for k, x in dict(t=3, holm=.05, dsr=.95, stress=0, ex_top=0, untouched=False,
                         paper_matched=1, independent_review=None, costs_verified=False,
                         version='other', end='2025-12-01').items():
            self.assertFalse(screen([(V, [W], dict(E, **{k:x}))])[1], k)
        for k, x in dict(net=.1, dd=.15, policy_version='other').items():
            self.assertFalse(screen([(V, [dict(W, **{k:x})], E)])[1], k)

    def test_rank(self):
        rows = [(s, [dict(W, policy_version=s, net=r, dd=d)], dict(E, version=s))
                for s, r, d in [('a', .21, .03), ('b', .21, .02), ('c', .2, .01)]]
        self.assertEqual(screen(rows)[1], ['b','a','c'])
        rows[1][1][0]['benchmark'] = .09
        with self.assertRaises(ValueError):
            screen(rows)

    def test_empty_or_invalid(self):
        self.assertFalse(screen([(V, [], E)])[1])
        for bad in [dict(days=1), dict(net=float('nan'))]:
            with self.assertRaises(ValueError):
                screen([(V, [dict(W, **bad)], E)])

    def test_paper_gate(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'KILL'
            self.assertEqual(paper_gate([(V, [W], {})], path).reserve(T,S), 'unverified')
            gate = paper_gate([(V, [W], E)], path)
            self.assertEqual(gate.reserve(T,S), 'reserved')
            state = json.loads(gate.dump())
            state['filled'][T.key] = T.qty + 1
            with self.assertRaises(ValueError):
                Gate.restore(json.dumps(state), [V], path)
            for field in ('costs','qty'):
                state = json.loads(gate.dump())
                state['active'][0][field] = -1
                with self.assertRaises(ValueError):
                    Gate.restore(json.dumps(state), [V], path)

    def test_rehearsal(self):
        report = run()
        self.assertEqual(report['winners'], [])
        self.assertEqual(len(report['historical']), 8)
        for case in report['rehearsal'].values():
            self.assertEqual(len(case['windows']), 9)
            self.assertIn('untouched', case['review']['reasons'])
