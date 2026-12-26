import unittest
from interest import MIN, dates, point

class ContextTests(unittest.TestCase):
    def setUp(self):
        self.t=1704067200000
        self.end=self.t+240*MIN
        self.oi={self.t-5*MIN:100,self.t+235*MIN:125,self.end:2}

    def test_strictly_prior(self):
        rates={self.end-480*MIN:-.01,self.end:.04}
        self.assertEqual(point(self.t,self.oi,sorted(rates),rates),dict(oi=.25,funding=-.01))

    def test_stale(self):
        with self.assertRaises(ValueError):point(self.t,self.oi,[self.end-481*MIN],{})

    def test_missing_oi(self):
        with self.assertRaises(KeyError):point(self.t,{self.t:10,self.end:1},[self.t],{self.t:.1})

    def test_lock(self):
        with self.assertRaises(ValueError):dates([1798758000000])
