import unittest
from prepare510 import stop,paths,rsi
from study510 import *

class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=inputs()
        cls.a=list(gt())
        cls.b=list(lf(cls.rows))
        cls.c=list(pf(cls.rows))

    def test_ids(self):
        for tag,i,n,data in [('GT',191,20,self.a),('LF',151,20,self.b),('PF',121,10,self.c)]:
            self.assertEqual([x[0] for x in data],[tag+str(i+j) for j in range(n)])

    def test_partitions(self):
        self.assertEqual(rsi([2]*15),50)
        self.assertEqual(rsi(list(range(1,16))),100)
        self.assertEqual(rsi(list(range(15,0,-1))),0)
        for i,v in [(0,-17.614),(10,-15.413)]:
            a=self.a[i:]
            self.assertAlmostEqual(a[0][7],v,3)
            for group in ([1,2],[3,4],[5,6,7]):
                for k in (3,4,6,7,8):
                    self.assertAlmostEqual(a[0][k],sum(a[j][k] for j in group))

    def test_gap_touch_and_miss(self):
        self.assertEqual(stop(1,100,.01,98,105,95),98)
        self.assertEqual(stop(-1,100,0,103,105,97),103)
        self.assertEqual(stop(-1,100,.01,98,99,97),99)
        self.assertIsNone(stop(1,100,0,102,105,101))

    def test_causality(self):
        r=dict(start=0,end=3600,entry=100,side=1,exit=106,funding=-.1)
        bars=[[0,100,104,99,102],[1800,103,107,99,105]]
        self.assertEqual(paths(r,bars,{'1800':.1/103},0),[100,-.1,101,-.1,103,-.1])
        bars[0][-1]=101
        self.assertEqual(paths(r,bars,{'1800':.1/103},0),[106,-.1]*3)

    def test_exits(self):
        self.assertAlmostEqual(self.b[0][7],72.880,3)
        self.assertEqual(self.b[4][3],969)
        self.assertAlmostEqual(self.b[4][7]-self.b[4][6],29.125,3)
        for i in range(5):
            for k in (3,4,5,6,7,8):
                self.assertAlmostEqual(self.b[i][k],sum(self.b[j+i][k] for j in (5,10,15)))

    def test_budget(self):
        streams=lanes(self.rows)
        for y in (2024,2025):
            w,d=scale(streams,y)
            for k in d:
                self.assertAlmostEqual(w[k]*d[k],100*min(d.values()))
            restricted={k:[r for r in g if r['start']<stamp(y+1)] for k,g in streams.items()}
            self.assertEqual(scale(restricted,y),(w,d))
        for i in (1,2,3,4):
            for k in (3,6,8,9):
                self.assertAlmostEqual(self.c[4+i][k],(self.c[0][k]+self.c[i][k])/2)
