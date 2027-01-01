import unittest
from path120 import state

class Tests(unittest.TestCase):
    def test_symmetric(self):
        for s in (-1,1):
            self.assertEqual(state(s,100,[100+s]),'held')
            self.assertEqual(state(s,100,[100+s,100]),'inside')
            self.assertEqual(state(s,100,[100-s,100+s]),'reclaimed')

    def test_prefix(self):
        p=[99,101,98]
        self.assertEqual(state(1,100,p[:2]),'reclaimed')
        self.assertEqual(state(1,100,p),'inside')

    def test_invalid(self):
        for p in ([],[float('nan')],[0],[float('inf')]):
            with self.assertRaises(ValueError):
                state(1,100,p)
