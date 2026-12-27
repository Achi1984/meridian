import unittest
from clock56 import normalize,aggregate,D,BAR,signal

class Tests(unittest.TestCase):
    def test_numeric_noise_only(self):
        self.assertEqual(normalize(D('0.09655999999999999'),D('.00001')),D('.09656'))
        with self.assertRaises(ValueError):normalize(D('.096561'),D('.00001'))
    def test_boundary(self):
        tape={}
        for ts in [BAR-1,BAR,BAR+1]:
            aggregate(tape,ts,D(ts),D(1))
        self.assertEqual(tape[0][-1],1)
        self.assertEqual(tape[BAR],[BAR,BAR+1,BAR,BAR+1,2])
    def test_short(self):
        with self.assertRaises(ValueError):signal([[D(1)]*5]*96)
