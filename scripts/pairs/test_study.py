import unittest
from datetime import date
from study import (BLOCKS, COINS, Gap, beta, drawdown, estimate, leg, pair,
                   schedule, signal, stats, weight)


class TestPairs(unittest.TestCase):
    def setUp(self):
        self.data = {}
        for j,c in enumerate(COINS):
            for d in range(-75,9):
                self.data[d*24,c] = dict(ref=100+(j+1)*((d+75)%11),
                    share=50+d,marks=[100]*24,enter=100,exit=102,
                    rates={24*d+i:(8,(j-2)*.001) for i in [0,8,16]})

    def test_schedule(self):
        for _,first,end in BLOCKS:
            for h in (6,24,72,168):
                jobs=list(schedule(first,end,h))
                self.assertEqual(jobs[0],first)
                self.assertTrue(all(24*(b-a).days>=h for a,b in zip(jobs,jobs[1:])))
                self.assertLess(jobs[-1].toordinal()+(20+h)//24,end.toordinal())
                self.assertLess(end,date(2027,1,1))

    def test_pair_rules(self):
        for j,c in enumerate(COINS):
            self.data[-168,c]['ref']=100
            self.data[0,c]['ref']=100+j
        self.assertEqual(signal(self.data,0,'strength'),('XRP','BTC'))
        self.assertEqual(signal(self.data,0,'funding'),('BTC','XRP'))
        self.assertEqual(signal(self.data,0,'rotation'),('BTC','ETH'))
        self.data[-48,'BTC']['share']=0.5
        self.assertIsNone(signal(self.data,0,'rotation'))
        self.data[0,'XRP']['rates'][16]=(8,-.003)
        self.assertEqual(signal(self.data,0,'rotation'),('XRP','BTC'))

    def test_timing(self):
        before=estimate(self.data,0)
        pick=signal(self.data,0,'funding')
        self.data[0,'XRP']['rates'][20]=(4,-.01)
        self.data[24,'BTC']['ref']=1
        self.assertEqual(estimate(self.data,0),before)
        self.assertEqual(signal(self.data,0,'funding'),pick)

    def test_betas(self):
        values=beta([dict(BTC=x,ETH=2*x+.2,SOL=x,XRP=x) for x in range(60)])
        self.assertAlmostEqual(values['ETH'],2)
        self.assertAlmostEqual(weight(2,1),1/3)
        with self.assertRaises(Gap):
            weight(-1,1)

    def test_symmetric_price_change(self):
        a=leg(self.data,0,'BTC',1,6)
        b=leg(self.data,0,'XRP',-1,6)
        path,r=pair(a,b,.5)
        self.assertEqual(len(path),8)
        self.assertAlmostEqual(r['gross'],0)
        self.assertAlmostEqual(r['funding_paid'],-1.5)
        self.assertAlmostEqual(r['net'],-.52)
        self.assertAlmostEqual(r['stress'],-2.54)
        self.assertAlmostEqual(r['long_net']+r['short_net'],r['net'])

    def test_settlements(self):
        self.data[0,'BTC']['rates']={20:(2,.02),22:(2,.001)}
        self.data[24,'BTC']['rates']={24:(2,.001),26:(2,.001)}
        x=leg(self.data,0,'BTC',1,6)
        self.assertAlmostEqual(x[-1][2],.003)
        del self.data[24,'BTC']['rates'][24]
        with self.assertRaises(Gap):
            leg(self.data,0,'BTC',1,6)

    def test_interval_change_after_exit(self):
        self.data[24,'SOL']['rates']={24:(4,-.02),28:(2,.01)}
        self.data[0,'SOL']['rates'][20]=(4,-.02)
        with self.assertRaisesRegex(Gap,'unclear final funding'):
            leg(self.data,0,'SOL',1,6)
        self.data[24,'SOL']['rates'][28]=(4,.01)
        self.assertAlmostEqual(leg(self.data,0,'SOL',1,6)[-1][2],-.02)

    def test_same_hour_close(self):
        self.data[24,'ETH']['rates'][44]=(4,.01)
        self.data[24,'ETH']['enter']=110
        x=leg(self.data,0,'ETH',1,24)
        self.assertAlmostEqual(x[-1][0],.1)
        self.assertAlmostEqual(x[-1][2],.007)

    def test_joint_dd(self):
        self.assertEqual(drawdown([[0,40,5],[-2,-20,3]]),55)

    def test_trim(self):
        trades=[dict(net=x,stress=-x-10,cost=1,funding_paid=0,residual_beta=0)
                for x in [-2,1,7,-4,1,0]]
        st=stats(trades,[[r['net']] for r in trades])
        self.assertEqual((st['ex5'],st['double_ex5']),(-4,-17))
