import json
from pathlib import Path
from unittest import TestCase
from cost66 import D, report, measure, demo


class Costs(TestCase):
    def test_pins(self):
        a,b=report().values()
        self.assertEqual((a['closed'],b['closed'],b['unfilled']),(9,26,12))
        self.assertAlmostEqual(a['cost_2x']['excluding_best_3'],.28797873757)
        self.assertAlmostEqual(b['cost_2x']['excluding_best_3'],-.00109789562)
        for x in (a,b):
            self.assertAlmostEqual(x['cost_1x']['net']-x['cost_2x']['net'],x['recorded_cost'])

    def test_rerank_and_funding(self):
        rows=[(i,D(i),D(1),D(0),D(i+1)) for i in range(3)]
        rows.append((3,D(10),D(1),D(7),D(4)))
        r=measure(rows)
        self.assertEqual(r['cost_1x']['excluding_best_3'],1)
        self.assertEqual(r['cost_2x']['excluding_best_3'],-3)

    def test_empty_or_duplicates(self):
        for rows in [[],[(1,D(1),D(1),D(1),D(1))]*4]:
            with self.assertRaises(ValueError):
                measure(rows)

    def test_invalid_fills(self):
        d=json.loads(Path('fib66.json').read_text())['fib']
        d['demo'][0]['exit']='0'
        with self.assertRaises(ValueError):
            demo(d)
