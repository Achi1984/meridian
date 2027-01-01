import unittest
import pandas as pd
from inv41 import registry,report,paired_exit_check


class Inventory(unittest.TestCase):
    def test_summary(self):
        r,a=report()
        self.assertEqual((r['rows'],r['unique_ids'],len(a)),(316,314,8))
        self.assertFalse(a.runtime_change.any())
        self.assertEqual((r["too_few_to_remove_three"],r["evaluable_top3"],r["nonpositive_after_three_with_trades"]),(19,26,24))
        self.assertEqual(r['positive']+r['loss']+r['flat'],r['usable_closed_net'])
        self.assertEqual(r['positive_without_top3']+r['nonpositive_without_top3']+r['unknown_top3'],r['positive'])
        self.assertEqual(r['exits']['inferred_shared_algo_starts'],8)
        self.assertEqual(r['dated_after_cut'],0)

    def test_conflict(self):
        d=pd.read_csv('variants.csv')
        d.loc[d.duplicated('strategy_id'),'closed']=777
        with self.assertRaises(ValueError):
            registry(d,pd.read_csv('inventory.csv'))

    def test_duplicate_exit(self):
        e=pd.read_csv('exits.csv')
        with self.assertRaises(ValueError):
            paired_exit_check(pd.concat([e,e.iloc[:1]]),None)
