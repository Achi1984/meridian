import unittest
from pathlib import Path
import pandas as pd
from equal_risk import ROOT, compare_path, evaluate

class RiskReplay(unittest.TestCase):
    def test_locked_cases(self):
        actual=evaluate()
        expected=pd.read_csv(ROOT/'risk.csv')
        pd.testing.assert_frame_equal(actual,expected,rtol=0,atol=5.1e-9)
        self.assertEqual(len(actual),16)
        self.assertTrue((actual.vol_target_pct==5).all())
        self.assertTrue((actual.weight_pct<=100).all())
    def test_no_leverage(self):
        with self.assertRaises(ValueError):
            compare_path(pd.Series([1000,1000,1000], index=pd.date_range('2000',periods=3)))
    def test_no_duplicate(self):
        with self.assertRaises(ValueError):
            compare_path(pd.Series([900,1100],index=pd.to_datetime(['2000-01-01']*2)))
    def test_missing_data(self):
        with self.assertRaises(ValueError):
            compare_path(pd.Series([1000,float('nan'),1100],index=pd.date_range('2000',periods=3)))
