import unittest
from copy import deepcopy
from engine108 import advance, initial, validate, BAR, HOLD, MAKER, FEE, GRACE

START = 1000*BAR


def bars(end, active=True):
    rows = [dict(time=end-i*BAR, low=98, open=98, close=98.5,
                 high=99, volume=2000, quote=200000) for i in range(97,0,-1)]
    if active:
        rows[-1].update(open=101, high=102, close=100, volume=4000, quote=400000)
    return rows


class Feed:
    delay = 30000
    ticks = []
    rates = []

    def now(self):
        return START+1000*BAR

    def book(self, c):
        return dict(time=START+self.delay,T=START+self.delay-50,
                    bids=[[100.,100],[99.95,5],[99.90,30]], asks=[[100.01,100]])

    def tick(self,c):
        return .01

    def lot(self,c):
        return .1

    def minimum(self,c):
        return .1

    def trades(self,c,a,b):
        return [r for r in self.ticks if a <= r['T'] <= b]

    def funding(self,c,a,b):
        return [r for r in self.rates if a <= r['fundingTime'] <= b]


class EngineTest(unittest.TestCase):
    def setUp(self):
        self.feed = Feed()
        self.seed = initial(START)
        self.s,self.events = advance(self.seed, START, {'A':bars(START)}, self.feed)

    def test_orders(self):
        self.assertEqual(self.s['pending']['A']['limit'], 99.95)
        self.assertEqual(self.s['pending']['A']['queue'],5)
        self.assertEqual(self.s['pending']['A']['lots'],100)
        self.assertAlmostEqual(self.s['free'],5000-999.5*(1+MAKER))
        self.assertEqual(self.seed['orders'],0)
        self.assertEqual(advance(self.s,START,{},self.feed),(self.s,[]))
        end = START+BAR
        s,events = advance(self.s,end,{'A':bars(end,False)},self.feed)
        self.assertEqual(events[0]['action'],'expired')
        self.assertEqual(s['free'],5000)

    def test_fill_funding_and_exit(self):
        self.feed.ticks = [
            dict(a=1,T=START+30010,m=True,p=99,q=500), # before latency
            dict(a=2,T=START+31000,m=False,p=99,q=500), # taker buy
            dict(a=3,T=START+34000,m=True,p=99.95,q=5),
            dict(a=4,T=START+35000,m=True,p=99.95,q=2),
            dict(a=5,T=START+BAR,m=True,p=99,q=100)]
        self.feed.rates = [dict(fundingTime=t, fundingRate='.001',markPrice='100')
                           for t in (START, START+4*BAR, START+HOLD, START+HOLD+BAR)]
        s,events = advance(self.s,START+4*BAR,{'A':bars(START+4*BAR,False)},self.feed)
        self.assertEqual(s['partials'],1)
        self.assertEqual(s['positions']['A']['qty'],2)
        self.assertEqual(s['funding'],.2)
        end = START+HOLD+BAR
        s,events = advance(s,end,{'A':bars(end,False)},self.feed)
        self.assertEqual(s['closed'],1)
        self.assertEqual(s['funding'],.4)
        fees = 2*(99.95*MAKER+98.5*FEE)
        self.assertAlmostEqual(s['realized'],2*(98.5-99.95)-.4-fees)
        self.assertAlmostEqual(s['net'],s['realized'])
        self.assertAlmostEqual(s['equity_stress'],5000+s['realized']-fees)
        self.assertEqual(events[-1]['at'], START+HOLD)

    def test_multiple_partial_prints(self):
        self.feed.ticks = [
            dict(a=i,T=START+35000+i,m=True,p=99.95,q=q)
            for i,q in enumerate([5.01, .1, .2],1)]
        s,ev = advance(self.s,START+BAR,{'A':bars(START+BAR,False)},self.feed)
        self.assertAlmostEqual(s['positions']['A']['qty'],.3)
        self.assertEqual(s['positions']['A']['at'],START+35002)
        self.assertEqual(s['partials'],1)

    def test_through(self):
        self.feed.ticks = [dict(a=20,T=START+45000,m=True,p=99.90,q=20)]
        s,_ = advance(self.s,START+BAR,{'A':bars(START+BAR,False)},self.feed)
        self.assertEqual(s['partials'],0)
        self.assertEqual(s['positions']['A']['qty'],10)
        self.assertAlmostEqual(s['equity'],5000-999.5*(1+MAKER)+985*(1-FEE))

    def test_blocked(self):
        for reason in ('late','volume','spread','depth','marketable','queue unknown'):
            f = Feed()
            b = bars(START)
            ob = f.book('A')
            if reason == 'late':
                ob['time'] = ob['T'] = START+GRACE+1
            if reason == 'volume':
                b[-1]['quote'] = 99999
            if reason == 'spread':
                ob['asks'] = [[101.,100]]
            if reason == 'depth':
                ob['asks'] = [[100.01,1]]
            if reason == 'marketable':
                ob.update(bids=[[99,500]], asks=[[99.01,500]])
            if reason == 'queue unknown':
                ob['bids'] = ob['bids'][:1]
            f.book = lambda c: ob
            s,events = advance(self.seed,START,{'A':b},f)
            self.assertEqual(events[0]['reason'],reason)
            self.assertEqual(s['orders'],0)
        s,events = advance(self.seed, START, {'A':bars(START),'B':bars(START)}, self.feed)
        self.assertEqual(s['orders'],1)
        self.assertEqual(events[-1]['reason'],'correlation')

    def test_invalid(self):
        for patch in (dict(live=True),dict(equity=5010),dict(free=5000),dict(orders=2)):
            with self.assertRaises(ValueError):
                validate(dict(self.s, **patch))
        for panel in ({'B':bars(START+BAR)}, {'A':bars(START)}):
            with self.assertRaises(ValueError):
                advance(self.s, START+BAR, panel, self.feed)
        bad = deepcopy(self.s)
        bad['pending']['A']['limit']=10
        with self.assertRaises(ValueError):
            validate(bad)
        self.feed.ticks = [dict(a=20,T=START+45000,m=True,p=99.90,q=-1)]
        with self.assertRaises(ValueError):
            advance(self.s, START+BAR, {'A':bars(START+BAR)}, self.feed)
