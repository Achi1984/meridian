import unittest
from datetime import date, timedelta
from tempfile import TemporaryDirectory
from pathlib import Path
from portfolio import MR, allocations, convert, simulate, stress, target, replay

D = date(2024,1,31)

class Portfolio(unittest.TestCase):
    def test_gate(self):
        n = dict.fromkeys(MR,100)
        self.assertIn('pair_mr',allocations(n))
        n['MR08']=99
        self.assertNotIn('pair_mr',allocations(n))

    def test_rules(self):
        for w in allocations().values():
            self.assertAlmostEqual(sum(w.values()),1)
        self.assertEqual(allocations()['RE146_60'],{'RE146':.6,'183':.2,'algo':.2})

    def test_fx(self):
        self.assertAlmostEqual(convert(.1,'USD',1,.9),-.01)
        rows = [(D,{'RE134':0})]
        with self.assertRaises(ValueError):
            simulate(rows,1000,7,'RE134')
        self.assertGreater(simulate(rows,1000,7,'RE134',fx={D:1.1,D-timedelta(days=1):1})['net'],90)

    def test_cap(self):
        w = allocations()['pair']
        h = [{'algo':x,'183':x} for x in range(63)]
        self.assertEqual(target(w,h[:62],True),{})
        self.assertEqual(target(w,h,True),{'algo':.25,'183':.25})
        self.assertEqual(target(w,[{'algo':0,'183':0}]*63,True),{})

    def test_costs(self):
        for bp in (7,14):
            out = simulate([(D,{'btc':0})],10000,bp,'btc_hold',monthly=False)
            self.assertAlmostEqual(out['net'],-out['transfer_fees'])
            self.assertAlmostEqual(out['net'],-20000*bp/(10000+bp))

    def test_rebalance(self):
        rows = [(D,{'183':.1,'algo':-.1}),(D+timedelta(days=1),{'183':-.1,'algo':.1})]
        a = simulate(rows,1000,7,'pair')
        b = simulate(rows,1000,7,'pair',monthly=False)
        self.assertGreater(a['net'],b['net'])
        self.assertGreater(a['transfer_fees'],b['transfer_fees'])

    def test_bad_windows(self):
        for d in (date(2027,1,1), date(2026,12,1), D+timedelta(days=2)):
            with self.assertRaises(ValueError):
                simulate([(D,{'btc':0}), (d,{'btc':0})],1000,7,'btc_hold')
        with self.assertRaises(ValueError):
            simulate([(D,{'btc':float('nan')})],1000,7,'btc_hold')

    def test_stress(self):
        self.assertEqual(stress([1,2,-1,-2]),-3)

    def test_hash(self):
        with TemporaryDirectory() as folder:
            Path(folder,'flows_OKX_7_215.csv').write_text('unexpected')
            with self.assertRaises(ValueError):
                replay(folder,'OKX',7,1000)
