import unittest
from pathlib import Path
import csv
import bridge as b


class BridgeTest(unittest.TestCase):
    def test_partial_exits_across_week(self):
        day=86400000
        start=1643414400000
        row=dict(entry=start,exit=start+day,symbol='ALGO',sleeve='algo',size=50,pnl=5)
        rows=[row,dict(row,exit=start+2*day,pnl=-8)]
        trades,weeks,days=b.consolidate(rows,'early')
        self.assertEqual(trades,[(100,-3)])
        self.assertEqual(weeks[:2],[5,-8])
        self.assertEqual((len(weeks),days),(101,702))

    def test_reject_duplicate_and_locked(self):
        row=dict(entry=1643414400000,exit=1643414500000,symbol='ALGO',sleeve='algo',size=50,pnl=5)
        for case in [[row,row],[dict(row,exit=1796083200000)],[dict(row,pnl=float('nan'))]]:
            with self.assertRaises(ValueError):
                b.consolidate(case,'early')

    def test_identity(self):
        v=b.factors([-3,0,9,1],14)
        self.assertEqual(b.result(v),7)
        self.assertEqual(b.bridge(v,v),[0]*5)

    def test_separable(self):
        v=(100,1,.5,5,-4)
        other=(100,1,.75,5,-4)
        self.assertEqual(b.bridge(v,other),[0,0,225,0,0])

    def test_stress(self):
        self.assertEqual(b.stress([-1,-11,1,1]),-12)

    def test_bootstrap(self):
        self.assertEqual(list(b.bootstrap([1,1],[3,3])),[(1,1),(3,3),(2,2)])

    def test_tables(self):
        def read(name):
            with Path(__file__).with_name(name+'.csv').open() as f:
                return list(csv.DictReader(f))
        data=read('bridge_stats')
        for r in read('bridge_effects'):
            parts=[q for q in data if all(q[k]==r[k] for k in ('bp','leg','unit'))]
            self.assertEqual(len(parts),2)
            self.assertAlmostEqual(float(r['delta']),float(parts[1]['net'])-float(parts[0]['net']),6)
            self.assertAlmostEqual(float(r['delta']),sum(float(r[k]) for k in b.FACTORS),6)
