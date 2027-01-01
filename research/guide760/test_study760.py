import unittest
from study760 import *

class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=list(gt())
        cls.b=list(lf())
        cls.c=list(pf())

    def test_ids(self):
        for tag,i,n,rows in [('GT',291,20,self.a),('LF',251,20,self.b),('PF',171,10,self.c)]:
            self.assertEqual([x[0] for x in rows],[tag+str(i+j) for j in range(n)])

    def test_momentum(self):
        self.assertEqual(self.a[0][3]+self.a[10][3],107)
        for j in (0,10):
            for i in (1,3,5):
                for k in range(3,8):
                    self.assertAlmostEqual(self.a[j][k],self.a[j+i][k]+self.a[j+i+1][k])

    def test_stop(self):
        self.assertFalse(blocked([(4,-10),(4,7)],4))
        self.assertTrue(blocked([(4,-5),(5,30)],8))
        self.assertFalse(blocked([(4,-5),(86401,-5)],86400))
        self.assertTrue(blocked([(86400,-6)],86400))

    def test_overlap(self):
        for c in ('SOL','WLD'):
            g=[r for r in okrows() if r['coin']==c]
            self.assertTrue(all(x['end']<=y['start'] for x,y in zip(g,g[1:])))
            self.assertTrue(all(r['side'] in (-1,1) and 0<r['size']<=100 for r in g))

    def test_venue(self):
        for i in range(4):
            for k in (3,4,5,6,7,9):
                self.assertAlmostEqual(self.b[i][k],sum(self.b[i+j][k] for j in (4,8,12)))
        for i in range(1,20,4):
            for k in (3,4,5,6,7,9):
                self.assertAlmostEqual(self.b[i][k],self.b[i+1][k]+self.b[i+2][k])
        self.assertAlmostEqual(self.b[0][5],112.510,3)

    def test_reference(self):
        self.assertAlmostEqual(self.c[0][11],140.990,3)
        self.assertAlmostEqual(self.c[5][11],-16.278,3)
        for row in self.c:
            self.assertAlmostEqual(row[8]+row[9],row[11])
            self.assertAlmostEqual(row[11]-2*row[10],row[13])

    def test_sample(self):
        d=list(depth())
        self.assertEqual(len(d),6)
        for r in d:
            self.assertTrue(0<=r[2]<=5000 and 0<=r[3]<=5000 and r[8]>=0)
