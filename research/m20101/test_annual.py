import csv
from datetime import date
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import annual as a


class Annual(unittest.TestCase):
    def test_calendar(self):
        for y in a.YEARS:
            self.assertEqual(a.span(y,'feb_nov'),(date(y,2,1),date(y,11,30)))
        self.assertEqual(a.span(2026,'available')[1],date(2026,11,30))
        with self.assertRaises(ValueError):
            a.span(2027,'feb_nov')

    def test_snapshot(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'data'
            p.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                a.read(p)

    def test_identity(self):
        x=[5,-2,0,9,-3]
        self.assertAlmostEqual(a.result(a.factors(x)),sum(x))

    def test_effects(self):
        effects=a.decompose((5,.8,4,-1),(5,.8,2,-1))
        self.assertAlmostEqual(effects['win'],-8)
        self.assertAlmostEqual(sum(effects.values()),-8)

    def test_normalize(self):
        rows=[dict(size=50.,gross=3.,cost=1.,funding=.2,net=2.2)]
        self.assertAlmostEqual(a.summary(rows,'per100')['net'],4.4)

    def test_positive_top5(self):
        rows=[dict(size=50.,gross=n,cost=0.,funding=0.,net=n) for n in (1,2,-4,-1)]
        self.assertEqual(a.summary(rows,'actual')['ex5'],-5)

    def test_reconciled(self):
        def read(name):
            with Path(__file__).with_name(name+'.csv').open() as source:
                return list(csv.DictReader(source))
        data=read('annual')
        coins=read('annual_coins')
        effects=read('annual_effects')
        self.assertEqual(len(data),24)
        for row in data:
            parts=[q for q in coins if all(row[k]==q[k] for k in ('bp','sample','unit','year'))]
            self.assertEqual(len(parts),6)
            for k in ('entries','net','cost','gross','funding'):
                self.assertAlmostEqual(sum(float(q[k]) for q in parts),float(row[k]),6)
            self.assertAlmostEqual(float(row['gross'])-float(row['cost'])+float(row['funding']),
                                   float(row['net']),6)
        for row in effects:
            self.assertAlmostEqual(sum(float(row[k]) for k in a.FACTORS),float(row['delta']),6)
