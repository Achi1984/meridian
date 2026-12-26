import unittest
from study195 import warn,merge,DAY
from history import LOCK

class Study(unittest.TestCase):
    def test_closed_only(self):
        t=50*DAY
        self.assertTrue(warn(t,[(t-28*DAY,-.1),(t,1.),(t+1,1.)]))
        self.assertFalse(warn(t,[(t-28*DAY-1,-1.),(t,-.1)]))
        self.assertFalse(warn(t,[]))
        self.assertFalse(warn(t,[(t-1,.1),(t-2,-.1)]))

    def test_sale_before_entry(self):
        a,b=(1,3),(3,5)
        self.assertEqual(merge([b],[a]),[a,b])
        with self.assertRaises(ValueError):
            merge([a],[(2,5)])

    def test_locked(self):
        with self.assertRaises(ValueError):
            warn(LOCK,[])
