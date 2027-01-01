from itertools import product
from unittest import TestCase
from math import prod
from compare300 import ratios,span,pairs
from models import exit_price,simulate
from oracles.pnl300_ref import net

def bars(*rows):
    return [(*r,r[0],100) for r in rows]

class TestExit(TestCase):
    def test_priority(self):
        for d in (-1,1):
            i,p,s,on=exit_price(bars((100,104,96)),0,d,True)
            self.assertEqual((i,s,on),(0,'sl',False))
            self.assertAlmostEqual(p,100-d*1.5)

    def test_no_lookahead(self):
        for d in (-1,1):
            a=bars((100,102,99),(101,102,100)) if d==1 else bars((100,101,98),(99,100,98))
            i,p,s,on=exit_price(a,0,d,True)
            self.assertEqual((i,s,on),(1,'lock',True))
            self.assertAlmostEqual(p,100+d*.5)
            with self.assertRaises(ValueError):exit_price(a,0,d,False)

    def test_exact_touch(self):
        a=bars((100,101.5,99),(101,102,100.5))
        self.assertEqual(exit_price(a,0,1,True),(1,100.5,"lock",True))

    def test_gap(self):
        a=bars((100,102,99),(99,104,98))
        self.assertEqual(exit_price(a,0,1,True),(1,99,'gap',True))

    def test_no_arm_on_target(self):
        self.assertEqual(exit_price(bars((100,103,99)),0,1,True)[2:],('tp',False))

    def test_cost_and_funding(self):
        data=dict(bars=bars((100,101,99),(101,103,100)),rates={0:.04,1:.001},gaps=set())
        x=simulate(data,0,1,'follow')
        self.assertAlmostEqual(x['net'][2],net(100,102.5,1,[(101,.001)],21))
        data['gaps']={1}
        with self.assertRaises(ValueError):simulate(data,0,1,'follow')

class TestCoverage(TestCase):
    def test_all_subsets(self):
        def leg(j,r,n):
            return dict(last=j+n,net=[r]*3,armed=False,status='tp' if r>0 else 'sl')
        rows=[dict(j=j,optional=j%3!=0,follow=leg(j,.02 if j%2 else -.01,j%4),
                   reverse=leg(j,-.01 if j%2 else .02,(j+1)%3)) for j in range(1,10)]
        outcomes=[]
        for flags in product([True,False],repeat=6):
            choices=iter(flags)
            events=[r for r in rows if not r['optional'] or next(choices)]
            def play(a):
                busy=0
                picks=[]
                for x in events:
                    if x['j']>busy:
                        picks.append(x)
                        busy=x[a]['last']
                return prod(1+x[a]['net'][0] for x in picks),picks
            a,p=play('follow')
            b,_=play('reverse')
            outcomes.append((150*a,b/a,10000*sum(x['reverse']['net'][0]-x['follow']['net'][0] for x in p)/len(p)))
        for v,w in zip(zip(*outcomes),[span(rows,'follow')['end'],ratios(rows,'reverse','follow')[0],pairs(rows,'reverse')['avg_bp']]):
            self.assertAlmostEqual(min(v),w[0])
            self.assertAlmostEqual(max(v),w[1])
