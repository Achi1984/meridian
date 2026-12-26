from pathlib import Path
import unittest
from flow import stats,flows,END

class FlowTest(unittest.TestCase):
    def test_weighted(self):
        self.assertEqual(stats([1]*9+[91],[1]*9+[1],10),(.1,False))

    def test_no_future(self):
        self.assertEqual(stats([2]*10+[-1],[1]*10+[999],10),(.5,False))

    def test_easing(self):
        # Both intervals have identical buy share, absolute sales fall.
        self.assertEqual(stats([2]*10+[1]*5,[1]*10+[.5]*5,15),(.5,True))

    def test_invalid(self):
        for v,b in [(0,0),(1,2),(1,-1),(float('nan'),0)]:
            with self.assertRaises(ValueError):
                stats([v]*10,[b]*10,10)

    def test_bounds(self):
        for t in (END,1798758000000):
            with self.assertRaises(ValueError):
                flows(Path('/absent'),[t])
