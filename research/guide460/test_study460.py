import unittest
from study460 import *

class Guide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=inputs()
        cls.a=list(gt())
        cls.b=list(lf(cls.rows))
        cls.c=list(pf(cls.rows))

    def test_ids(self):
        for prefix,start,n,data in [('GT',171,20,self.a),('LF',131,20,self.b),('PF',111,10,self.c)]:
            self.assertEqual([x[0] for x in data],[prefix+str(i) for i in range(start,start+n)])

    def test_btc(self):
        for p,k in [('97.999',-1),('98',0),('102',0),('102.001',1)]:
            self.assertEqual(state('100',p),k)
        self.assertIsNone(state('',100))
        for i,n,v in [(0,248,215.417),(10,171,181.886)]:
            a=self.a[i:]
            self.assertEqual(a[1][3],n)
            self.assertAlmostEqual(a[0][7],v,3)
            for k in (3,4,7,8):
                self.assertAlmostEqual(a[1][k],a[2][k]+a[5][k]+a[6][k])
                self.assertAlmostEqual(a[9][k],a[0][k]-a[3][k]-a[7][k])

    def test_sizes(self):
        for r in self.rows:
            self.assertTrue(0<risk(r,True)<=risk(r,False)<=100)
            self.assertEqual(risk(r,True)/risk(r,False),.5 if r['rising'] else 1)
        self.assertAlmostEqual(self.b[0][8],72.880,3)
        for i in range(5):
            self.assertAlmostEqual(self.b[i][8],sum(self.b[i+j][8] for j in (5,10,15)))
        for i in range(0,20,5):
            self.assertAlmostEqual(self.b[i+4][9],self.b[i+2][9]+self.b[i+3][9])

    def test_accounts(self):
        for r in self.c:
            self.assertEqual(r[3]+r[5],1478 if r[1]=='A120' else 1434)
            self.assertAlmostEqual(1000+r[7]+r[8],r[9])
            self.assertLess(r[-1],r[9])
        for i in (0,5):
            self.assertAlmostEqual(self.c[i+1][8],self.b[0][8])
            self.assertAlmostEqual(self.c[i+2][8],29.125,3)
            self.assertEqual(self.c[i+3][3:6],self.c[i+4][3:6])

    def test_no_fallback(self):
        r=dict(self.rows[0],rising=False,limit=None)
        self.assertEqual(simulate([r],'Adaptiv')[:3],[0,0,1])
        self.assertEqual(simulate([dict(r,rising=True)],'Adaptiv')[:3],[1,0,0])
        with self.assertRaises(AssertionError):
            simulate([r,r],'Fix')
