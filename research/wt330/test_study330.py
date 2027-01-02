from itertools import product
from unittest import TestCase
from math import prod
from study330 import direction,group,pressure,portfolio,rho,split,diagnostics,START,BAR,utc
from oracles.pressure_ref import classify

class Tests(TestCase):
    def test_grid(self):
        self.assertTrue(utc(96).startswith('2026-05-02T00:00'))
        self.assertTrue(utc(96+504*4-1).startswith('2026-05-22T23:45'))

    def test_seconds_and_size(self):
        xs=[(0,-1,50),(0,-1,60),(20,-1,40),(59,-1,80),(8,1,1000)]
        self.assertEqual(direction(xs),(-1,230))
        self.assertEqual(direction(xs[:3]),(0,0))
        self.assertEqual(direction(xs[:3]+[(60,-1,1)]),(0,0))
        self.assertEqual(direction(xs+[(2,1,2),(4,1,1)]),(0,0))

    def test_time(self):
        x=START+BAR
        self.assertEqual(group(START,[(x-1,x,x,1,100)]),{})
        with self.assertRaises(ValueError):group(START,[(x,x,x+4*BAR,1,100)])

    def test_signed_flow(self):
        for d in (-1,1):
            for b,c in product([0,5,8,10],repeat=2):
                p,q=pressure(d,10,b,20,c*2)
                self.assertEqual((p>0,q<p,q<=0),classify(d,10,b,20,c*2))
        with self.assertRaises(ValueError):pressure(1,1,2,1,0)

    def test_ties(self):
        self.assertAlmostEqual(rho([1,1,3],[1,2,3]),3**.5/2)
        self.assertIsNone(rho([1,1],[2,3]))
        self.assertIsNone(rho([],[]))
        self.assertAlmostEqual(rho([2,4,1],[2,1,3]),-1)

    def test_cohorts(self):
        rows=[dict(optional=0,signal=1,exhausted=1,strength=.3,r=-.01),
              dict(optional=0,signal=1,exhausted=0,strength=.6,r=.02),
              dict(optional=0,signal=0,exhausted=0,strength=.8,r=-.04),
              dict(optional=1,signal=1,exhausted=1,strength=None,r=-.07)]
        result=diagnostics(rows)
        self.assertEqual(result['n'],2)
        self.assertAlmostEqual(result['all_pressure']['delta'],0)
        self.assertAlmostEqual(result['base_pressure']['delta'],300)
        self.assertIsNone(split(rows[:1])['delta'])

    def test_busy_and_missing(self):
        rows=[dict(k=i,signal=i!=7,optional=i%2,last=i+2+i%4,r=.02 if i%3 else -.01,
                   z=.015 if i%3 else -.015,triple=.01 if i%3 else -.02) for i in range(12)]
        result=portfolio(rows)
        exact=[]
        for choices in product([True,False],repeat=6):
            taken=[]
            for row in rows:
                if not row['signal'] or row['optional'] and not choices[row['k']//2]:continue
                if not taken or taken[-1]['last']<row['k']+2:taken.append(row)
            exact.append([150*prod(1+r[name] for r in taken) for name in ('r','z','triple')]+
                         [len(taken),sum(r['r']>0 for r in taken)])
        for k,values in zip(('base','double','triple','trades','wins'),zip(*exact)):
            self.assertAlmostEqual(result[k][0],min(values))
            self.assertAlmostEqual(result[k][1],max(values))

    def test_no_candidates(self):
        self.assertEqual(portfolio([])['base'],[150,150])

    def test_gap_sensitivity(self):
        from study330 import mean_bounds
        from statistics import mean
        known=[-.2,.1]
        possible=[-.6,.01,.4,.5]
        exact=[mean(known+[x for x,b in zip(possible,mask) if b]) for mask in product([0,1],repeat=4)]
        low,high=mean_bounds(known,possible)
        self.assertAlmostEqual(low,min(exact))
        self.assertAlmostEqual(high,max(exact))
