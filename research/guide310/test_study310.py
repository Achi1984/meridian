import unittest
from study310 import *


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=inputs()
        cls.small=[r for r in cls.rows if r['name']!='Trend']

    def test_control(self):
        g=list(gt(self.rows))
        self.assertEqual(len(g),20)
        for r,v in zip(g,[281.364,-141.348,30.258]):
            self.assertAlmostEqual(r[6],v,places=3)
            self.assertLessEqual(r[10],r[9])
        for a,b in [(3,7),(14,18),(18,20)]:
            self.assertAlmostEqual(fsum(x[6] for x in g[a:b]),g[1][6])
        self.assertAlmostEqual(g[12][6]+g[13][6],g[6][6])

    def test_clock(self):
        r=dict(start=0,end=5400,side=1)
        self.assertIsNone(first(r,[(0,-1),(900,1),(3600,-1)]))
        self.assertEqual(first(r,[(1800,-1)]),3600)
        self.assertEqual(first(r,[(1900,-1),(900,-1)]),1800)

    def test_events(self):
        e=events()
        self.assertEqual([len(e[k]) for k in ('BTC','ALGOUSDT','WLDUSDT','proxy')],[218,20,108,674])
        for k in ('BTC','Coin','proxy'):
            for r,t in affected(self.small,e,k):
                self.assertTrue(r['start']<t<r['end'])
                self.assertEqual(t%1800,0)

    def test_impact(self):
        g=list(lf(self.small))
        self.assertEqual(len(g),15)
        for i in [0,5,10]:
            self.assertAlmostEqual(g[i][7],fsum(r[7] for r in g[i+1:i+4]))

    def test_scaling(self):
        self.assertAlmostEqual(scaled([(100,.1),(50,-.1)],75),2.5)
        with self.assertRaises(ValueError):
            scaled([(100,.1)],101)

    def test_matched(self):
        p=list(pf(self.rows))
        self.assertEqual(len(p),15)
        for i in range(0,15,5):
            g=p[i:i+5]
            self.assertEqual(len(set(x[6] for x in g)),1)
            self.assertEqual(len(set(x[10] for x in g)),1)
            for x in g:
                self.assertTrue(0<x[6]<=x[4])
                self.assertLess(x[8],x[7])
                self.assertLessEqual(x[9],x[7])

    def test_cost_stress(self):
        g=[r for r in self.small if r['year']==2024 and r['name']!='A240']
        self.assertEqual([x[0] for x in legs(g,'Kelly',11)],[x[0] for x in legs(g,'Kelly',22)])
        self.assertEqual(list(legs(g,'Kelly',22,22)),[])

    def test_duplicates(self):
        for name in ('WLD','A120'):
            rows=[r for r in self.small if r['name']==name]
            self.assertTrue(all(b['start']>=a['end'] for a,b in zip(rows,rows[1:])))
