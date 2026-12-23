import unittest
import pandas as pd
from trend import concentration, signals


class TrendTest(unittest.TestCase):
    def test_signals(self):
        self.assertEqual(signals(list(range(1,32))), (True,True))
        self.assertEqual(signals([1]*31), (False,False))
        self.assertEqual(signals([100]+[1]*20+[2]*10), (False,True))
        with self.assertRaises(ValueError):
            signals([1]*30)

    def test_positive_weeks_only(self):
        self.assertEqual(concentration(pd.Series([7.,-4.,-5.,1.]),pd.Series([1,1,2,3])),
                         (4.,100.,-5.))

    def test_archives(self):
        phases = pd.read_csv('phases.csv')
        trends = pd.read_csv('trend.csv').set_index('model')
        for side in ['long','short']:
            for age in [7,14,30,60,90]:
                rows = phases[(phases.side==side)&(phases.age==age)]
                total = rows[rows.phase=='all'].iloc[0]
                parts = rows[rows.phase!='all']
                self.assertEqual(total.n,parts.n.sum())
                self.assertAlmostEqual(total.net,parts.net.sum(),places=5)
                if age==60:
                    self.assertEqual(total.net,trends.loc[side,'net'])
        self.assertEqual(trends.n.unique().tolist(),[550])
        self.assertLess((trends.net-trends.double).std(),.00001)
