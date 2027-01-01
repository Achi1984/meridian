import unittest
from study660 import *
from trend660 import accelerating


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=trades()
        cls.a=list(gt())
        cls.b=list(lf(cls.d))
        cls.c=list(pf(cls.d))

    def test_ids(self):
        for tag,i,n,data in [('GT',251,20,self.a),('LF',211,20,self.b),('PF',151,10,self.c)]:
            self.assertEqual([x[0] for x in data],[tag+str(i+j) for j in range(n)])

    def test_slope(self):
        b=[[0,0,0,0,x] for x in [9,8,7,6,5,4,3]]
        self.assertFalse(accelerating(b,7))
        b[-1][-1]=2
        self.assertTrue(accelerating(b,7))

    def test_reference(self):
        for j,n,v in [(0,78,239.202),(10,56,193.224)]:
            self.assertEqual(sum(r[4] for r in self.a[j+8:j+10]),n)
            self.assertAlmostEqual(self.a[j+1][7],v,3)
        self.assertEqual(sum(r[3] for r in self.b[::2]),9619)
        for i,v in enumerate([154.641,112.510,84.127,107.481,72.433]):
            self.assertAlmostEqual(self.c[i][7],v,3)

    def test_timing(self):
        for c in COINS+['WLD']:
            for mode in ('neutral','maker','mix'):
                rows=self.d[c,mode]
                self.assertTrue(rows)
                for r in rows:
                    self.assertTrue(0<r['size']<=100)
                    self.assertEqual(r['start']==r['end'],r['kind']=='miss')
                self.assertTrue(all(a['end']<=b['start'] for a,b in zip(rows,rows[1:])))

    def test_costs(self):
        for r in self.c:
            self.assertAlmostEqual(r[7]-2*r[6],r[9])
            self.assertAlmostEqual(r[9],sum(r[-3:]))
        for k in (4,5,6,7):
            self.assertAlmostEqual(sum(r[k] for r in self.b[1::2]),self.c[6][k+2])
        r=dict(kind='active',entry=100,exit=100,size=100,funding=1,side=-1,start=0,year=2024,coin='X')
        self.assertAlmostEqual(metric([r])[6],.34)
        self.assertAlmostEqual(metric([dict(r,kind='maker')])[6],.52)

    def test_no_passive_when_missing(self):
        for issue in read('issues.csv'):
            if issue['reason']=='noquote':
                for mode in ('maker','mix'):
                    for r in self.d[issue['coin'],mode]:
                        if r['start']==int(issue['start']):
                            self.assertNotEqual(r['kind'],'maker')
