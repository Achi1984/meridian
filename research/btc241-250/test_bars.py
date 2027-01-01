import unittest
from bars250 import signal,exit_minutes,pd

class Test(unittest.TestCase):
    def test_level(self):
        h=[10.]*20+[12.]
        l=[8.]*20+[1.]
        c=[9.]*20+[10.]
        self.assertEqual(signal(h,l,c)[:3],(True,2.,10.))
        h[-1]=10
        self.assertFalse(signal(h,l,c)[0])
        h[-1]=12
        c[-1]=11
        self.assertFalse(signal(h,l,c)[0])

    def test_gap(self):
        a=signal([10.]*6+[13.]*15,[9.]*6+[12.]*15,[9.]*6+[12.]*15)
        self.assertAlmostEqual(a[1],17/14)

    def test_exit(self):
        self.assertEqual(exit_minutes(10,1,[9,8,7,9,10,12,13]),30)
        self.assertEqual(exit_minutes(10,1,[9]*7),120)
        with self.assertRaises(ValueError):
            exit_minutes(10,0,[9]*7)
