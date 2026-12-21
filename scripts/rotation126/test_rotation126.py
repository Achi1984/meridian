import unittest
from model126 import breakout,allow,indicator,DAY
from study126 import simulate,charges,HOUR
from board126 import global_share
from fetch126 import dominance

class TestRotation(unittest.TestCase):
    def test_book(self):
        for side in (-1,1):
            t=DAY*600
            bars={'A':{t+i*DAY:[100+i,0,0,0,0] for i in range(5)}}
            pay={'A':{t+i*DAY:.001 for i in range(5)}}
            signals={t:[(-1,'A',side)]}
            phases={t+i*DAY:{} for i in range(5)}
            r,trades=simulate('both',3,bars,pay,signals,phases,t,t+5*DAY)
            self.assertEqual(len(trades),1)
            self.assertEqual(r['missing'],0)
            self.assertAlmostEqual(r['net'],round(200/101*(side*(3-.306)-.205),2))
    def test_lag(self):
        t=DAY*600
        hist={t-DAY*j:[4,6,2,4,11000000] for j in range(1,22)}
        for j in range(2,9): hist[t-j*DAY]=[4,6,3,5,11000000]
        hist[t-DAY]=[4,8,3,7,20000000]
        self.assertEqual(breakout(hist,t),1)
        hist[t]=[0,0,0,0,0]
        self.assertEqual(breakout(hist,t),1)
        del hist[t-3*DAY]
        self.assertEqual(breakout(hist,t),0)
    def test_funding(self):
        f={j*HOUR:[8,.0001] for j in (0,8,16,24)}
        self.assertAlmostEqual(charges(f,0),.0003)
        del f[16*HOUR]
        self.assertIsNone(charges(f,0))
    def test_switch(self):
        for phase in ('neutral','unknown','bull','bear'):
            for side in (1,-1):
                self.assertEqual(allow('switch',dict(phase=phase),side),phase==('bull' if side==1 else 'bear'))
    def test_dominance(self):
        self.assertEqual(dominance({'rows':[[1,'BTC',0,0,99]]+[[2,'X',0,0,1]]*99}),50)
        self.assertIsNone(global_share({'data':{'updated_at':1,'market_cap_percentage':{'btc':50}}},2*DAY))
    def test_no_future(self):
        t=DAY*600
        a={t-j*DAY:5 for j in range(1,210)}
        p={'BTC':a,'ETH':a}
        b=indicator(p,{},{t:80,t-DAY:12},t,None,None)
        self.assertEqual(b['fear'],12)
        self.assertEqual(b['phase'],'unknown')
        a[t]=1000
        self.assertEqual(indicator(p,{},{t:1,t-DAY:12},t,None,None),b)
    def test_halt(self):
        t=DAY*600
        bars={'A':{t+i*DAY:[100 if i<2 else 1]*5 for i in range(9)}}
        pay={'A':{t+i*DAY:0. for i in range(9)}}
        signals={t+i*DAY:[(-1,'A',1)] for i in range(9)}
        r,trades=simulate('long',3,bars,pay,signals,{k:{} for k in signals},t,t+9*DAY,protect=True)
        self.assertTrue(r['halted'])
        self.assertEqual(len(trades),1)
