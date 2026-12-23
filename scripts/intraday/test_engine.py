import csv
import io
import itertools
import unittest
from engine import evaluate,generate,aligned,sign_p,holm,correlation


class TestEngine(unittest.TestCase):
    def test_exact_ties(self):
        for days in ([1,-2,3,0], [1,-1], [1]*10, [0]*5, [-2,-1]):
            sums = [sum(a*b for a,b in zip(days,s)) for s in itertools.product([-1,1],repeat=len(days))]
            self.assertEqual(sign_p(days),sum(t>=sum(days) for t in sums)/len(sums))

    def test_family(self):
        self.assertEqual(holm({'a':.01,'b':.012,'c':.6}),{'a':.03,'b':.03,'c':.6})

    def test_full_wait_and_reversal(self):
        x = [[100,100.1]]*11
        y = [[100,100.2]]*5+[None]+[[100,101]]*5
        a,b = generate(x,y,1,25)
        self.assertEqual((a['entry_min'],a['exit_min']),(6,10))
        self.assertEqual((a['side'],b['side']),('long','short'))
        self.assertAlmostEqual(a['net_bp'],49.75)
        self.assertAlmostEqual(b['stress_bp'],-206.5)
        self.assertFalse(list(generate(x,y,5,25)))
        y[7] = None
        self.assertFalse(list(generate(x,y,1,25)))

    def test_lag_and_gaps(self):
        x = [[1,1],[1,2],None,[1,5]]
        y = [[1,1],[1,2],[1,8],[1,5]]
        self.assertEqual(list(aligned(x,y,1)),[(1.,3.)])
        self.assertEqual(correlation([(1,2),(2,4)]),(1.,2.))

    def test_missing_data_blocks_acceptance(self):
        obj = dict(sessions={'2026-12-02':390},symbols={},bars={})
        stats,trades = evaluate(obj,csv.writer(io.StringIO()))
        self.assertEqual((len(stats),len(trades)),(280,560))
        self.assertTrue(all(r['p']==1 and not r['passes_both'] for r in trades))
