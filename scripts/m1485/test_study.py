import unittest
from datetime import date
import pandas as pd
from study import signals,settle,calculate,D

class Audit(unittest.TestCase):
    def test_gap(self):
        rates=[[i,8,.001,100] for i in range(0,121,8)]
        self.assertAlmostEqual(settle(rates,100),1.5)
        for i in range(len(rates)):
            self.assertIsNone(settle(rates[:i]+rates[i+1:],100))

    def test_lag_and_tie(self):
        day=date(2025,3,1)
        a={day-i*D:[100] for i in range(22)}
        a[day]=[1000]
        self.assertEqual(signals(a,day),(0,0))
        a[day-D]=[99]
        self.assertEqual(signals(a,day),(-1,-1))
        a[day-2*D]=[99]
        self.assertEqual(signals(a,day),(-1,0))

    def test_end(self):
        with self.assertRaises(ValueError):
            calculate(pd.DataFrame([dict(day='2026-11-26',last='2026-11-30',coin='A')]))

    def test_missing_oi(self):
        r=dict(day='2025-01-01',last='2025-05-01',coin='A',status='ok',
               entry=100,exit=100,paid=1,oi=float('nan'),funding=.1)
        v=calculate(pd.DataFrame([r])).iloc[0]
        self.assertEqual(v.group,'missing')
        self.assertAlmostEqual(v.short,.86)
