import unittest
from risk51 import mark,dd,Q,path,WINDOWS

class Risk(unittest.TestCase):
    def test_roundtrip(self):
        points=list(mark({0:100,Q:80,Q*2:110},{0:1,Q:.001,Q*2:-.001},0,2*Q,200,7))
        self.assertAlmostEqual(points[-1][1],20+.06-.294)
        self.assertAlmostEqual(points[-1][2],.294)
        self.assertAlmostEqual(points[-1][3],.06)
        self.assertGreater(dd(1000+p[1] for p in points),4)

    def test_off_grid(self):
        self.assertEqual([r[0] for r in mark({1:1,Q:1,Q+1:1},{},1,Q+1,100,14)],[Q,Q+1])

    def test_missing(self):
        with self.assertRaises(ValueError):
            list(mark({0:1,2*Q:1},{},0,2*Q,500,7))

    def test_end_lock(self):
        end=WINDOWS['OKX'][1]
        with self.assertRaises(ValueError):
            path(None,'OKX','ALGO',end-Q,end)

    def test_unrealized(self):
        self.assertAlmostEqual(dd([1000,1200,900,1100]),25)

    def test_skip_missing_midpoint_only(self):
        missing=set()
        rows=list(mark({0:1,2*Q:1},{},0,2*Q,100,14,missing))
        self.assertEqual(missing,{Q})
        self.assertEqual([x[0] for x in rows],[0,2*Q])
        with self.assertRaises(ValueError):
            list(mark({0:1,2*Q:1},{Q:.001},0,2*Q,100,14,set()))
        with self.assertRaises(ValueError):
            list(mark({0:1,Q:1},{},0,2*Q,100,14,set()))
