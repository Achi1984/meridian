import unittest
from types import SimpleNamespace
import numpy as np
from rebuild import check, limits, ordinal, path


class IndependentBook(unittest.TestCase):
    def test_cutoff(self):
        with self.assertRaises(ValueError):
            ordinal('2026-12-01')

    def test_funding_before_reduction(self):
        bars = np.full((121,4),100.)
        bars[58] = [100,113,100,112]
        bars[119] = [100,100,89,90]
        bars[120,0] = 85
        s = path(1,100,100,.10,bars,[[0,1,0,100],[60,1,.01,100],[120,1,.01,100]])
        self.assertEqual((s.end,s.take),(120,60))
        self.assertAlmostEqual(s.funding[-1],-.015)
        self.assertAlmostEqual(s.proceeds[-1],.925)

    def test_short_gap_and_stop_priority(self):
        s = path(-1,100,100,.10,[[100,100,85,85],[100,111,100,110],[120,120,120,120]],[[0,1,0,100]])
        self.assertIsNone(s.take)
        self.assertAlmostEqual(s.proceeds[-1],1.2)

    def test_size(self):
        s = SimpleNamespace(side=-1,dist=.1)
        self.assertAlmostEqual(limits(950,1000,0,0,s,.001)[1],2.375)
        self.assertEqual(limits(1000,1000,15,0,s,.001)[0],0)
        self.assertAlmostEqual(limits(1000,1000,0,999,s,.001)[0],1/.502)

    def test_delta_detected(self):
        with self.assertRaises(ValueError):
            check({'net':.01},{'net':'0'},'changed')


if __name__=='__main__':
    unittest.main()
