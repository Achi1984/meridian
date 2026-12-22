import json
from unittest import TestCase
from engine132 import DAY, initial, advance, validate

T=20500*DAY
LONG=[(-1e8,'ETH',1)]
SHORT=[(-1e8,'ETH',-1)]


class Paper(TestCase):
    def test_isolated_direction(self):
        for phase in ('bull','bear','neutral','unknown'):
            for signals in (LONG,SHORT):
                for variant in ('switch','bull'):
                    s=initial(variant,T)
                    u,events=advance(s,T,{'ETH':100},{},signals,phase)
                    self.assertFalse(s['positions'])
                    go=(signals==LONG and phase=='bull') or (variant=='switch' and signals==SHORT and phase=='bear')
                    self.assertEqual(bool(u['positions']),go)
                    if go:
                        self.assertEqual(events[0]['amount'],50.)
                        self.assertAlmostEqual(u['equity'],999.9)
                        self.assertAlmostEqual(u['equity_stress'],999.8)
                    else:
                        self.assertEqual(events[0]['reason'],'phase')
                    self.assertEqual(advance(u,T,{},{},[],phase),(u,[]))

    def test_fourteen_days(self):
        for side in (-1,1):
            s,_=advance(initial('switch',T),T,{'ETH':100},{},LONG if side==1 else SHORT,'bull' if side==1 else 'bear')
            for i in range(1,15):
                s,e=advance(json.loads(json.dumps(s)),T+i*DAY,{'ETH':100+i},{'ETH':.001},[],'unknown')
                self.assertEqual(s['closed'],int(i==14))
            self.assertEqual(e[-1]['reason'],'time')
            self.assertAlmostEqual(s['cost'],.107)
            self.assertAlmostEqual(s['funding'],side*.0005*sum(range(100,114)))
            self.assertAlmostEqual(s['net'],7*side-s['funding']-s['cost'])
            self.assertAlmostEqual(e[-1]['net'],s['net'])

    def test_daily_and_permanent(self):
        for price,halt in [(170,False),(405,True)]:
            s,_=advance(initial('switch',T),T,{'ETH':100},{},SHORT,'bear')
            s,e=advance(s,T+DAY,{'ETH':price},{'ETH':0},LONG,'bull')
            self.assertFalse(s['positions'])
            self.assertEqual(s['pauses'],1)
            self.assertEqual(s['halted'],halt)
            self.assertEqual(e[-1]['reason'],'halt' if halt else 'daily')
            u,_=advance(s,T+2*DAY,{'ETH':price},{},LONG,'bull')
            self.assertEqual(bool(u['positions']),not halt)

    def test_missing_and_corrupt(self):
        s,_=advance(initial('bull',T),T,{'ETH':100},{},LONG,'bull')
        for d,o,r in [(2,100,0),(1,None,0),(1,100,None),(1,100,float('nan'))]:
            with self.assertRaises(ValueError):
                advance(s,T+d*DAY,{'ETH':o},{'ETH':r},[],'neutral')
        for k,v in [('live',True),('equity',2000),('max_dd',20),('funding',100)]:
            with self.assertRaises(ValueError):
                validate(dict(s,**{k:v}))

    def test_priority(self):
        prices={'DOGE':1,'BCH':300,'ETH':3000,'ADA':.5}
        signals=[(-i*1e8,c,1) for i,c in enumerate(prices,1)]
        s,e=advance(initial('switch',T),T,prices,{},signals,'bull')
        self.assertEqual(set(s['positions']),{'ADA','ETH','BCH'})
        self.assertEqual(e[-1]['reason'],'capacity')
        self.assertAlmostEqual(e[1]['amount'],49.9975)
