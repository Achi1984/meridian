import unittest
from study710 import *
from prepare710 import active_signals,STEP


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=data()
        cls.a=list(gt())
        cls.b=list(lf(cls.d))
        cls.c=list(pf(cls.d))

    def test_ids(self):
        for tag,i,n,rows in [('GT',271,20,self.a),('LF',231,20,self.b),('PF',161,10,self.c)]:
            self.assertEqual([x[0] for x in rows],[tag+str(i+j) for j in range(n)])

    def test_signal(self):
        t=STEP*100
        bars={i:[i,99,100,98,99] for i in range(t-49*1800,t,1800)}
        bars[t-1800][-1]=101
        btc={t-STEP:102,t-43*STEP:100,t:90}
        self.assertTrue(active_signals(t-1800,t+1800,bars,btc)[t][1])
        btc[t-STEP]=102.001
        self.assertFalse(active_signals(t-1800,t+1800,bars,btc)[t][1])

    def test_lanes(self):
        for j,n,v in [(0,358,112.510),(10,318,72.711)]:
            self.assertEqual(self.b[j][3],n)
            self.assertAlmostEqual(self.b[j][6],v,3)
            for k in range(3,9):
                self.assertAlmostEqual(self.b[j][k],sum(row[k] for row in self.b[j+1:j+4]))
        for c,n,a,b,x,y in match(self.d):
            self.assertEqual(n+a,len(self.d[c,'neutral','BN']))
            self.assertEqual(n+b,len(self.d[c,'neutral','OKX']))

    def test_allocation(self):
        e=[(0,2,'WLD',60),(0,1,'SOL',50),(1,3,'SOL',40),(1,4,'WLD',1),(2,5,'WLD',60)]
        self.assertEqual(allocate(e,100),([0,2,4],100))

    def test_budget(self):
        for i,r in enumerate(self.c):
            self.assertLessEqual(r[6],200 if i%5==0 else 100)
            self.assertAlmostEqual(r[7]+r[8],r[10])
            self.assertAlmostEqual(r[10]-2*r[9],r[12])
        self.assertEqual(self.c[0][3:6],[676,0,0])
        self.assertAlmostEqual(self.c[0][10],self.b[0][6]+self.b[10][6])
        self.assertEqual(self.c[5][3:6],[193,0,0])

    def test_filters(self):
        for j in (0,10):
            for i in (1,3,5):
                for k in range(3,8):
                    self.assertAlmostEqual(self.a[j][k],self.a[j+i][k]+self.a[j+i+1][k])
