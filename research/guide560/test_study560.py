import unittest
from study560 import *
from prepare560 import phase,wld as replay,STEP


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=list(gt())
        cls.b=list(lf())
        cls.c=list(portfolios())

    def test_ids(self):
        for tag,i,n,data in [('GT',211,20,self.a),('LF',171,20,self.b),('PF',131,10,self.c)]:
            self.assertEqual([x[0] for x in data],[tag+str(i+j) for j in range(n)])

    def test_trend(self):
        for j,(p,old,screen,new) in enumerate(panels()):
            a=self.a[j*10:]
            self.assertAlmostEqual(a[0][6],(215.417,181.886)[j],3)
            self.assertEqual(len(old)-len(screen),(78,56)[j])
            for i in [3,4,6,7]:
                self.assertAlmostEqual(a[2][i],a[0][i]-a[3][i]+a[4][i])
                self.assertAlmostEqual(a[2][i],a[5][i]+a[6][i])
            last={}
            for (coin,t),r in sorted(new.items()):
                self.assertGreater(t,last.get(coin,0))
                last[coin]=int(r['end'])

    def test_signal_time(self):
        b={0:'100',42*STEP:'102',43*STEP:'50'}
        self.assertEqual(phase(b,44*STEP-1),0)
        b[42*STEP]='97'
        self.assertEqual(phase(b,43*STEP),-1)

    def test_lock_is_delayed(self):
        t=stamp(2024)
        b=[[t+i*1800,100,101,99,100,1] for i in range(-48,0)]
        b.extend([[t,100,103,99,102,1],[t+1800,100,104,99,103,1],
                  [t+3600,100.5,102,98,101,1]])
        j=t//STEP*STEP-STEP
        btc={j:'100',j-42*STEP:'100'}
        r=list(replay(b,{},2024,btc,'phase'))[0]
        self.assertEqual(r[:5],(t+1800,t+3600,1,100,100.5))

    def test_wld(self):
        self.assertEqual(self.b[0][3],1211)
        self.assertAlmostEqual(self.b[0][7],72.880,3)
        for g in wld().values():
            self.assertTrue(all(x['end']<=y['start'] for x,y in zip(g,g[1:])))
        for i in range(5):
            for k in (3,7,9):
                self.assertAlmostEqual(self.b[i][k],sum(self.b[j+i][k] for j in (5,10,15)))

    def test_portfolio(self):
        for j in (0,5):
            a=self.c[j:]
            self.assertAlmostEqual(a[0][13],(.400,-.856)[j//5],3)
            self.assertAlmostEqual(a[0][13]-a[2][8],a[2][13])
            self.assertAlmostEqual(a[1][13],(a[0][13]+a[2][13])/2)
            for r in a[:5]:
                self.assertEqual(r[3]+r[5]+r[7],a[0][3])
                self.assertAlmostEqual(r[13],r[15]+r[17])
                self.assertAlmostEqual(r[10]-2*r[11],r[14])
