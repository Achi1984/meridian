import unittest
from datetime import date
import replay46 as r
from claude46 import weights
from copilot50 import without5
import report
from pathlib import Path
import csv

T=1643414400000
D=86400000
START=date(2022,1,29)

class Replay(unittest.TestCase):
    def trade(self,w,changes=None):
        return list(r.ledger('early',14,[[T,T+D,.01,.02,1.]],[],changes or {},'algo_half',{START:w}))

    def test_locked_at_entry(self):
        self.assertEqual(self.trade(.5)[0]['size'],240)
        self.assertEqual(self.trade(1.)[0]['size'],490)
        self.assertEqual(self.trade(.25)[0]['size'],120)

    def test_lot_split(self):
        rows=self.trade(1.,{str(T):[T+1,-.01,.5]})
        self.assertEqual([x['size'] for x in rows],[240,250])
        self.assertAlmostEqual(sum(x['pnl'] for x in rows),2.6)

    def test_future(self):
        with self.assertRaises(ValueError):
            list(r.ledger('OKX',7,[[T,1796083200000,.01,.02,1]],[],{},'algo_half',{}))

    def test_no_lookahead(self):
        h={START-r.regime.DAY*i:1. for i in range(1,201)}
        a=r.regime.signals(h,START,START)
        h[START]=10000.
        self.assertEqual(a,r.regime.signals(h,START,START))

    def test_reset(self):
        self.assertEqual(weights([1.]*201),[.75,.5])
        self.assertEqual(weights([1.]*200),[.75])

    def test_gaps(self):
        with self.assertRaises(ValueError):
            r.regime.signals({},START,START)

    def test_stress(self):
        self.assertEqual(without5([('2022-01-29',10),('2022-01-30',-20)]),-10)

    def test_reconciled(self):
        def read(name):
            with Path(__file__).with_name(name+'.csv').open() as f:
                return list(csv.DictReader(f))
        data=read('results')
        self.assertEqual(len(data),8)
        for row in data:
            risk=read('risk51dyn' if row['model']=='dyn' else 'risk51')
            match=[v for v in risk if (v['era'],v['bp'])==(row['era'],row['bp'])]
            self.assertEqual(len(match),1)
            self.assertAlmostEqual(float(row['net']),float(match[0]['net']),5)
            for clock in ('entry','exit'):
                rows=[v for v in read('phases') if v['clock']==clock and all(row[k]==v[k] for k in ('era','bp','model'))]
                self.assertEqual(sum(int(v['n']) for v in rows),int(row['n']))
                self.assertAlmostEqual(sum(float(v['net']) for v in rows),float(row['net']),5)
