import unittest
from study610 import *
from prepare610 import run

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=list(gt())
        cls.b=list(lf())
        cls.c=list(pf())

    def test_ids(self):
        for tag,i,n,data in [('GT',231,20,self.a),('LF',191,20,self.b),('PF',141,10,self.c)]:
            self.assertEqual([x[0] for x in data],[tag+str(i+j) for j in range(n)])

    def test_attribution(self):
        for j,delta in [(0,-10.416),(10,-.408)]:
            a=self.a[j:]
            self.assertAlmostEqual(a[0][8],delta,3)
            for i in range(3,10):
                self.assertAlmostEqual(a[0][i],a[2][i]+a[3][i])
                self.assertAlmostEqual(a[0][i],sum(t[i] for t in a[4:8]))

    def test_accounting(self):
        self.assertEqual(self.b[0][3],326)
        self.assertAlmostEqual(self.b[0][7],59.719,3)
        for k in (3,4,5,6,7):
            self.assertAlmostEqual(self.b[1][k],self.b[0][k]+self.b[18][k]-self.b[19][k])
            self.assertAlmostEqual(self.b[1][k],self.b[16][k]+self.b[17][k])
            for i in (0,1,8,9):
                self.assertAlmostEqual(self.b[i][k],sum(self.b[i+j][k] for j in (2,4,6)))

    def test_fees(self):
        for r in self.c:
            self.assertAlmostEqual(r[6]-r[7],r[8])
            self.assertAlmostEqual(r[8]-r[7],r[9])
        for i in (0,5):
            self.assertEqual(self.c[i+3][3:6],self.c[i+4][3:6])
            self.assertAlmostEqual(self.c[i+1][8],self.b[1 if not i else 9][6])

    def test_opposite_even_if_blocked(self):
        bars={t:[t,100,101,99,100] for t in range(0,7200,1800)}
        signals={0:(1,True,100,False,None,False),1800:(-1,False,100,False,None,False)}
        rows=list(run(0,7200,bars,{},signals,'neutral'))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0][1],1800)

    def test_missed_and_stop_first(self):
        bars={0:[0,100,101,99,100],1800:[1800,100,108,97,100]}
        signals={0:(1,True,100,False,None,False),1800:(1,True,100,False,99.9,False)}
        rows=list(run(0,3600,bars,{},signals,'maker'))
        self.assertEqual([r[-1] for r in rows],['miss','maker'])
        self.assertEqual(rows[1][4],98)
