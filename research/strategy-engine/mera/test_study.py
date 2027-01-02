import csv
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from prepare import DAY, state
from study import (ROOT, adjusted, allocation, ranking, read, report,
                   simulate, study, YEARS, PHASES)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read()
        cls.tables = study(cls.rows)

    def test_digest(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/'bad'
            p.write_bytes((ROOT/'panel.csv').read_bytes()[:-2])
            with self.assertRaises(ValueError):
                read(p)

    def test_no_future(self):
        d = date(2026,1,5)
        prices = {d-i*DAY: 300-i for i in range(1,229)}
        self.assertEqual(state(prices,d),'oben+')
        prices[d] = prices[d+DAY] = 0
        self.assertEqual(state(prices,d),'oben+')
        del prices[d-228*DAY]
        with self.assertRaises(KeyError):
            state(prices,d)

    def test_cutoff(self):
        from unittest.mock import patch
        with patch('study.allocation',wraps=allocation) as spy:
            study(self.rows)
        self.assertEqual(spy.call_count,630)
        for k,call in enumerate(spy.call_args_list):
            n = 47*(k//210) + k%21
            self.assertEqual(call.args[0],self.rows[n:n+26])

    def test_cash_and_correlation(self):
        h = [dict(x=i,y=i-50,z=1) for i in range(26)]
        self.assertEqual(allocation(h,['x','y']),[.25,0])
        self.assertEqual(allocation(h,['x','z']),[.5,0])
        self.assertEqual(allocation(h,['z']),[0])
        with self.assertRaises(ValueError):
            allocation(h[:-1],['x'])

    def test_costs(self):
        pnl,dd = simulate([[0]]*3,[[1]]*3,21)
        self.assertAlmostEqual(sum(pnl),1000*((1-.0021)/(1+.0021)-1))
        self.assertAlmostEqual(pnl[1],0)
        self.assertAlmostEqual(dd,-sum(pnl)/10)
        self.assertEqual(simulate([[.8]],[[0]],21),([0.],0))
        with self.assertRaises(ValueError):
            simulate([[.1]],[[1.01]],7)

    def test_blocks(self):
        self.assertEqual(adjusted([1]*21),60/128)
        self.assertEqual(adjusted([0]*21),1)
        self.assertEqual(adjusted([-1]*21),1)
        for data in [[1]*22,[float('nan')]*21]:
            with self.assertRaises(ValueError):
                adjusted(data)

    def test_ranking(self):
        self.assertEqual(ranking({2:[1,0],3:[1,1],1:[1,0],4:[10,-1]}),[3,1,2,4])
        for r in [{},{1:[0,1],2:[1,2,3]},{1:[float('inf'),0]}]:
            with self.assertRaises(ValueError):
                ranking(r)

    def test_completeness(self):
        for kind,table in zip(['ME','RA','EV'],self.tables):
            self.assertEqual([x['case'] for x in table],[f'{kind}{j:02d}' for j in range(1,31)])
        me,ra,ev = self.tables
        for m,a,e in zip(me,ra,ev):
            self.assertEqual(sum(m[p+'_n'] for p in PHASES),21)
            for bp in ('7','21'):
                total = sum(m[p+'_n']*(m[p+'_'+bp] or 0) for p in PHASES)
                self.assertAlmostEqual(total,a['fixed_'+bp+'_net'])
            self.assertEqual(a['dynamic_21_net'],e['dynamic_stress'])
        self.assertEqual(report(*self.tables),(ROOT/'Top10.md').read_text())

    def test_reference(self):
        with (ROOT/'check.csv').open() as f:
            ref = list(csv.DictReader(f))
        keys = set()
        for row in ref:
            key = (int(row['year']),int(row['id']),row['mode'],int(row['bp']))
            keys.add(key)
            year,j,mode,bp = key
            ra = self.tables[1][10*YEARS.index(year)+j-1]
            for metric in ['net','dd']:
                self.assertAlmostEqual(ra[f'{mode}_{bp}_{metric}'],float(row[metric]),delta=1e-9)
        self.assertEqual(len(keys),120)
        self.assertEqual(len(ref),120)
