import unittest
from rank import *

class TestRank(unittest.TestCase):
    def test_inventory(self):
        r=snapshot()
        self.assertEqual(len(r),314)
        self.assertEqual(set(r.index[r['class']=='A']),{ALGO,FIB})
        self.assertTrue((r.query("review=='konzentriert'").ex_top3<=0).all())
        self.assertFalse(r.index.duplicated().any())

    def test_ledger(self):
        r=snapshot()
        data=ledgers(r)
        self.assertEqual(data[ID].nunique(),86)
        self.assertEqual(len(data),1288)
        self.assertFalse(set(data[ID])&set(r.index[r['class']=='P']))

    def test_accounting(self):
        f=checked('fib.json')
        next(x for x in f['demo'] if x['state']=='closed' and x['frame']=='15m')['grossUSDC']='70'
        with self.assertRaises(ValueError):
            fib_rows(f)

    def test_time(self):
        d=pd.DataFrame({'net':[1,-4,2,6],'exit':[86400000,100,200,86400001]})
        x=diagnostics(d)
        self.assertEqual([x[k] for k in ['dd_units','days','green_days','omit_day','latter_half','omit3']],[4,2,1,-2,7,-4])

    def test_no_followup(self):
        f=checked('fib.json')
        self.assertGreater(f['asOf'],pd.Timestamp('2026-12-30T22:23:38Z').timestamp()*1000)
        self.assertEqual(len(fib_rows(f)),26)
        a=checked('algo.json')
        self.assertEqual(a['closed'],9)
        self.assertFalse(a['live'])
