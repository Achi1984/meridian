import unittest
import numpy as np
import pandas as pd
from controls import ASSETS, HERE, compare, control, rebalance

class Controls(unittest.TestCase):
    def setUp(self):
        dates=pd.to_datetime(['2024-12-27','2024-12-30','2024-12-31','2025-01-02','2025-01-03'])
        self.df=pd.DataFrame(100.,index=dates,columns=ASSETS+[s+'_open' for s in ASSETS])
        self.df['rate']=.5

    def test_all_paths(self):
        result=compare()
        self.assertEqual(len(result),32)
        old=pd.read_csv(HERE/'../ts71/comparison.csv')
        baseline=result[result.model.isin(['RE134','RE81'])].reset_index(drop=True)
        pd.testing.assert_frame_equal(baseline,old,rtol=0,atol=5.1e-9)
        pd.testing.assert_frame_equal(result,pd.read_csv(HERE/'results.csv'),rtol=0,atol=5.1e-9)

    def test_rebalance_fees(self):
        invested,cash=rebalance(np.zeros(3),1000,np.array([.5,0,.5]),'stress')
        self.assertEqual(cash,0)
        self.assertAlmostEqual(invested.sum(),(1000-1.4)/1.0006)
        np.testing.assert_array_equal(invested,rebalance(invested,cash,np.array([.5,0,.5]),'stress')[0])

    def test_liquidation(self):
        x=control(self.df,'SPY_GLD','base',2)
        self.assertEqual(x.iloc[0],1000)
        self.assertAlmostEqual(x.iloc[1],(1000-.7)/1.0003)
        self.assertAlmostEqual(x.iloc[-1],x.iloc[1]*(1-.0003)-.7)

    def test_interest(self):
        self.df['rate']=4.15
        x=control(self.df,'HalfCash','base',1)
        self.assertAlmostEqual(x.iloc[0],(1000-1.05)/1.00015)
        self.assertAlmostEqual(x.iloc[1],x.iloc[0]*(1+.5*.0365*3/365))

    def test_missing_open(self):
        self.df.iloc[3,self.df.columns.get_loc('SPY_open')]=np.nan
        with self.assertRaises(ValueError):
            control(self.df,'HalfCash','base',1)
