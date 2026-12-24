from types import SimpleNamespace
import unittest
import numpy as np
import pandas as pd
from stress70 import legs,summary


class StressCheck(unittest.TestCase):
    def trade(self,reason='time',partial=2):
        return SimpleNamespace(coin='TEST',minutes=4,partial=partial,amount=100,bp=10,reason=reason)

    def test_partial_and_fee_sign(self):
        rows=list(legs(self.trade(),[100,99,102,105,95,90],[1000,7,5100,1,950],500))
        self.assertAlmostEqual(rows[0]['delta'],-.999)
        self.assertAlmostEqual(rows[1]['delta'],-1.5015)
        self.assertAlmostEqual(rows[2]['delta'],2.5025)
        self.assertEqual([x['participation'] for x in rows],[10,1,5])
        self.assertEqual(rows[0]['depth_pct'],20)
        stats=summary(pd.DataFrame(rows))
        self.assertAlmostEqual(stats['adverse'],-2.5005)
        self.assertAlmostEqual(stats['delta'],.002)
        self.assertEqual(stats['over1'],2)

    def test_stop_floor(self):
        rows=list(legs(self.trade('stop',None),[100,101,103,112,107,106],[100]*5,None))
        self.assertEqual(rows[-1]['notional'],112)
        self.assertEqual(rows[-1]['delta'],0)

    def test_missing_follow_and_volume(self):
        rows=list(legs(self.trade('stop'),[100,101,102,104,106,np.nan],[0,9,np.nan,9,10],None))
        stats=summary(pd.DataFrame(rows))
        self.assertEqual((stats['known'],stats['zero_volume'],stats['delay_known']),(1,1,2))
        self.assertTrue(np.isnan(stats['delta']) and np.isnan(stats['adverse']))
