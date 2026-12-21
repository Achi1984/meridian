import unittest
from copy import deepcopy
from engine120 import advance, initial, validate, BAR, HOLD, MAKER, FEE

START = 1000*BAR


def bars(end, active=False):
    rows = [dict(time=end-i*BAR, low=98, open=98, close=98.5,
                 high=99, volume=2000, quote=200000) for i in range(97,0,-1)]
    if active:
        rows[-1].update(open=101, high=102, close=100, volume=4000, quote=400000)
    return {'A':rows}


class Feed:
    ticks = ()
    rates = ()
    delay = 30000

    def now(self):
        return START+1000*BAR

    def book(self, c):
        return dict(time=START+self.delay,T=START+self.delay-50,
                    bids=[[100.,100]], asks=[[100.01,100],[100.05,5],[100.10,30]])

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
        self.feed.ticks = [dict(a=1,T=START+35000,m=False,p=100.10,q=9)]
        self.fixed = self.post('fixed')
        self.atr = self.post('adaptive')

    def post(self, variant):
        seed = initial(START, variant)
        s, ev = advance(seed,START,bars(START,True),self.feed,['A'])
        self.assertEqual(seed['cash'],1000)
        self.assertEqual(seed['orders'],0)
        self.assertEqual(ev[0]['funding_shadow']['block'],'funding unknown')
        self.assertEqual(s['pending']['A']['limit'],100.05)
        self.assertEqual(s['pending']['A']['queue'],5)
        return s

    def test_expire_repeat_eligibility(self):
        self.assertEqual(advance(self.fixed,START,{},self.feed,[]),(self.fixed,[]))
        self.feed.ticks = [dict(a=1,T=START+35000,m=False,p=100.05,q=5)]
        end = START+BAR
        s, ev = advance(self.fixed,end,bars(end,True),self.feed,[])
        self.assertEqual([x['action'] for x in ev],['expired'])
        self.assertEqual(s['free'],1000)

    def test_partial_short_time_funding(self):
        self.feed.ticks = [
            dict(a=1,T=START+30050,m=False,p=100.05,q=500),
            dict(a=2,T=START+31000,m=True,p=100.05,q=500),
            dict(a=3,T=START+32000,m=False,p=100.04,q=500),
            dict(a=4,T=START+34000,m=False,p=100.05,q=5),
            dict(a=5,T=START+35000,m=False,p=100.05,q=.9),
            dict(a=6,T=START+BAR,m=False,p=100.05,q=100)]
        self.feed.rates = [dict(fundingTime=t,fundingRate='.001',markPrice='100')
                           for t in (START, START+4*BAR, START+HOLD, START+HOLD+BAR)]
        end = START+4*BAR
        s, ev = advance(self.fixed,end,bars(end),self.feed,[])
        self.assertEqual(s['partials'],1)
        self.assertEqual(s['positions']['A']['qty'],.9)
        self.assertAlmostEqual(s['funding'],-.09)
        end = START+HOLD+BAR
        s,ev = advance(s,end,bars(end),self.feed,[])
        fees = .9*(100.05*MAKER+98.5*FEE)
        self.assertAlmostEqual(s['realized'],.9*(100.05-98.5)+.18-fees)
        self.assertAlmostEqual(s['net'],s['realized'])
        self.assertAlmostEqual(s['equity_stress'],1000+s['realized']-fees)
        self.assertEqual(ev[-1]['at'],START+HOLD)

    def test_atr_entry_and_independence(self):
        self.feed.ticks.append(dict(a=2,T=START+36000,m=False,p=105,q=9))
        end = START+BAR
        b = bars(end)
        b['A'][-1]['high'] = 105
        s, ev = advance(self.atr,end,b,self.feed,[])
        self.assertEqual(s['stops'],1)
        self.assertEqual(ev[-1]['position']['mark'],105)
        f, _ = advance(self.fixed,end,b,self.feed,[])
        self.assertEqual(f['positions']['A']['amount'],190.095)
        self.assertFalse(self.fixed['positions'])

    def test_gap_stop_no_lookback(self):
        end = START+2*BAR
        b = bars(end)
        b['A'][-2]['high'] = 112
        b['A'][-1].update(high=108,open=108)
        s, ev = advance(self.atr,end,b,self.feed,[])
        self.assertEqual(s['stops'],1)
        self.assertEqual(ev[-1]['position']['mark'],108)

    def test_intermediate_drawdown(self):
        for price,reason in [(120,'daily'),(200,'halt')]:
            end = START+2*BAR
            b = bars(end)
            b['A'][-2].update(high=price,close=price)
            s, ev = advance(self.fixed,end,b,self.feed,[])
            self.assertEqual(s['status'],reason)
            self.assertFalse(s['positions'])
            self.assertEqual(ev[-1]['at'],START+BAR)
            self.assertEqual(ev[-1]['reason'],reason)

    def test_corruption(self):
        for key in ('equity','free','cash'):
            bad = deepcopy(self.fixed)
            bad[key] += 1
            self.assertRaises(ValueError,validate,bad)
        self.assertRaises(ValueError,advance,self.fixed,START+BAR,{},self.feed,[])


if __name__ == '__main__':
    unittest.main()
