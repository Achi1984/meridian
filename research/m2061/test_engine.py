import csv
from pathlib import Path
import unittest
from engine import simulate, allocate, correlated, inputs
from claude63 import allocate as reference
from copilot69 import peak

T=1643414400000
Q=900000


def example(mode,coef=None,offset=0):
    return simulate('early',14,[[T,T+4*Q,.1,.09,1]],
                    [[T+offset,T+6*Q,.02,.01,'ETH']],{},mode,
                    lambda symbol,t:coef)[0]


class TestLedger(unittest.TestCase):
    def test_rounding(self):
        for a in range(20):
            for b in range(20):
                for n in range(42):
                    self.assertEqual(allocate(a,b,n),reference(a,b,n))
        self.assertEqual(allocate(7,7,5),(3,2))

    def test_overflow(self):
        a,b=10**30,10**35
        self.assertEqual(allocate(a,b,a),reference(a,b,a))

    def test_bad(self):
        for x in (-1,True,.1):
            with self.assertRaises(ValueError):
                allocate(x,1,1)

    def test_deduplication(self):
        for m in ['cash','full']:
            self.assertFalse(any(x['base']=='183_half' and x['symbol']=='ALGO' for x in example(m)))

    def test_cap(self):
        for m in ['limit','cash','full','corr']:
            self.assertLessEqual(sum(r['size'] for r in example(m) if r['symbol']=='ALGO'),500)
        self.assertGreater(sum(r['size'] for r in example('fixed') if r['symbol']=='ALGO'),500)

    def test_correlation(self):
        for rho in [None,.8,1]:
            self.assertLessEqual(sum(r['size'] for r in example('corr',rho)),500)
        self.assertEqual(example('corr',.7999),example('limit'))
        with self.assertRaises(ValueError):
            correlated(float('nan'))

    def test_sale_before_entry(self):
        self.assertEqual(example('corr',1,4*Q),example('limit',None,4*Q))
        self.assertEqual(peak([(T,T+Q,100),(T+Q,T+2*Q,200)]),200)

    def test_split(self):
        rows,_=simulate('early',7,[[T,T+4*Q,.1,.09,1]],[],{str(T):[T+Q,.01,.5]},'limit')
        self.assertEqual(len(rows),4)
        self.assertEqual(sum(r['size'] for r in rows),500)

    def test_cutoff(self):
        with self.assertRaises(ValueError):
            simulate('OKX',7,[[T,1796083200000,.1,.09,1]],[],{},'cash')

    def test_tables(self):
        def read(name):
            with Path(__file__).with_name(name+'.csv').open() as f:
                return list(csv.DictReader(f))
        cases=read('comparison')
        parts=read('sleeves')
        self.assertEqual(len(cases),20)
        for c in cases:
            subset=[p for p in parts if all(c[k]==p[k] for k in ('era','bp','model'))]
            self.assertEqual(len(subset),2)
            self.assertAlmostEqual(sum(float(p['net']) for p in subset),float(c['net']),5)
