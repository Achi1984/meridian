import unittest
import pandas as pd
from winners71 import describe


class Winners(unittest.TestCase):
    def setUp(self):
        self.rows=pd.DataFrame([dict(entry=i*86400000,symbol='ADA',base=base,
            net4=i-3,ret4=i,vol4=1,fix48=base+2,fix72=base-1,dynamic=base)
            for i,base in enumerate([8,7,9,10,5,5,-2])])

    def test_ties_and_reconciliation(self):
        best,rest=describe(self.rows.iloc[::-1])
        self.assertEqual((best['n'],rest['n']),(5,2))
        self.assertIn('ADA@1970-01-05',best['top_entries_utc'])
        self.assertNotIn('ADA@1970-01-06',best['top_entries_utc'])
        self.assertEqual(best['positive4'],1)
        self.assertEqual(best['base']+rest['base'],self.rows.base.sum())
        self.assertEqual(best['fix48_delta'],10)
        self.assertEqual(best['fix72_delta'],-5)
        self.assertEqual(best['dynamic_better'],0)

    def test_no_reselection(self):
        first=list(describe(self.rows))[0]
        self.rows.loc[6,['net4','vol4','dynamic','fix72']]=999
        self.assertEqual(first,list(describe(self.rows))[0])

    def test_invalid(self):
        for df in (self.rows.iloc[:5],pd.concat([self.rows,self.rows.iloc[:1]]),
                   self.rows.assign(net4=float('nan'))):
            with self.assertRaises(ValueError):
                list(describe(df))
