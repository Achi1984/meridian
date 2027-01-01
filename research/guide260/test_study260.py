import unittest
from study260 import *


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a,cls.b=panels()
        cls.rows=signals(cls.a)
        cls.w,cls.events=windows()

    def test_reference(self):
        target=read(ROOT/'guide50/pf_algo.csv')
        g=[r for r in self.rows if r['name']=='A120' and r['year']==2026]
        self.assertEqual(len(g),len(target))
        for r,q in zip(g,target):
            self.assertEqual(datetime.fromtimestamp(r['start'],timezone.utc).strftime('%Y-%m-%d %H:%M:%S'),q['time'])
            self.assertAlmostEqual(r['entry'],float(q['in0']))
            self.assertAlmostEqual(r['exit'],float(q['out0']))
            self.assertAlmostEqual(r['funding'],-float(q['fund0']))
            self.assertAlmostEqual(ret(r,7),float(q['r0_7']))

    def test_gt(self):
        a=list(gt(self.a,self.b))
        self.assertEqual(len(a),20)
        for i in (0,10):
            self.assertAlmostEqual(a[i][5],a[i+3][5]+a[i+4][5])
            self.assertAlmostEqual(a[i+1][4],a[i+7][4])
        self.assertAlmostEqual(a[11][5]-a[17][5],-10.101,places=3)

    def test_times(self):
        for t in (1199,1200,3599,3600,4799,4800):
            self.assertEqual(block(t,-1,{0:1}),1200<=t<4800)
            self.assertFalse(block(t,1,{0:1}))

    def test_warnings(self):
        self.assertEqual(len(self.events),236)
        self.assertEqual(len(list(lf(self.rows,self.w,self.events))),15)

    def test_position(self):
        self.assertEqual(fraction([.01]*29),0)
        self.assertEqual(fraction([.01]*30),.1)
        self.assertEqual(fraction([-.1]*31),0)
        self.assertEqual(fraction([0]*31),0)

    def test_no_future(self):
        a=dict(name='Trend',coin='X',entry=1,exit=1.1,funding=0,side=1)
        rs=[dict(a,start=i,end=i+1) for i in range(32)]
        trace=[]
        sim(rs,{},11,'Kelly',trace)
        self.assertEqual([x[3] for x in trace],[31])

    def test_budget(self):
        rows=[dict(start=0,end=1,name='Trend',coin=c,entry=1,exit=1.1,funding=0,side=1)
              for c in 'AABCD']
        result=sim(rows,{},11,'Fix')
        self.assertEqual(result[:4],[3,1,0,1])
        self.assertEqual(result[5],300)

    def test_replay(self):
        out=list(pf(self.rows,self.events))
        self.assertEqual(len(out),15)
        for i in (0,5,10):
            self.assertAlmostEqual(out[i][9],out[i+4][9])
        self.assertTrue(all(r['start']<r['end'] for r in self.rows))
