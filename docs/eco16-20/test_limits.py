import unittest
from reconcile import costs,timing,ms
class Limits(unittest.TestCase):
    def test_minimum(self):
        self.assertEqual(timing(0,988000,990000)['residual_ms'],0)
    def test_early(self):
        with self.assertRaises(ValueError): timing(0,500,989999)
    def test_reversed(self):
        with self.assertRaises(ValueError): timing(0,990001,990000)
    def test_budget(self):
        self.assertEqual(costs(1000,5,0,0,1,20)['required_pct'],30)
    def test_zero(self):
        with self.assertRaises(ValueError): costs(0,0,0,0,0,0)
    def test_invalid(self):
        with self.assertRaises(ValueError): costs(1000,0,0,float('nan'),0,0)
    def test_window(self):
        for s in ['2026-12-01T10:00:00','2027-01-01T00:00:00Z']:
            with self.assertRaises(ValueError): ms(s)
