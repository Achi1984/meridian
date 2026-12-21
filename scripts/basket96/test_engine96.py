import json
from unittest import TestCase

from engine96 import BAR, FEE, MARKETS, COINS, MODES, MINUTES, seed, advance


class Basket(TestCase):
    def setUp(self):
        self.b={c:[dict(time=k*BAR,open=100.,close=100.,high=100.,low=100.,volume=1.)
                   for k in range(200)] for c in MARKETS}
        self.r={c:{} for c in MARKETS}
        self.start=97*BAR

    def trigger(self,c,v=2.):
        self.b[c][96].update(volume=v,high=103.,close=99.,low=99.)

    def until(self,s,n,first=0):
        return advance(s,{c:b[first:97+n] for c,b in self.b.items()},self.r)

    def test_roundtrip(self):
        self.trigger('ENA')
        for d in MINUTES:
            steps=d//15
            self.r['ENA']={self.start:.01,self.start+steps*BAR:.001}
            s=seed(self.start,minutes=d)
            mid,opened=self.until(s,steps)
            self.assertEqual(self.until(mid,steps),(mid,[]))
            self.assertAlmostEqual(mid['equity'],4998.60)
            self.assertAlmostEqual(mid['equity_stress'],4997.20)
            end,closed=self.until(mid,steps+1,steps)
            self.assertEqual((end,opened+closed),self.until(s,steps+1))
            self.assertEqual(len(closed),1)
            self.assertAlmostEqual(end['funding'],1.)
            self.assertAlmostEqual(end['net'],-2.4)
            self.assertAlmostEqual(end['equity_stress'],4996.20)
            self.assertAlmostEqual(end['max_dd'],.048)

    def test_shared_budget(self):
        for c in COINS:
            self.trigger(c)
        s=seed(self.start)
        mid,events=self.until(s,1)
        self.assertEqual(len(events),5)
        self.assertAlmostEqual(mid['cash'],0.)
        self.assertAlmostEqual(sum(e['amount']+e['entry_fee'] for e in events),5000.)
        self.assertLess(events[-1]['amount'],1000.)
        mid=json.loads(json.dumps(mid,sort_keys=True))
        self.assertEqual(self.until(mid,33)[0],self.until(s,33)[0])

    def test_modes(self):
        self.trigger('ICP',1.8)
        self.trigger('ETC',2.2)
        for mode in MODES:
            mid,events=self.until(seed(self.start,mode),1)
            self.assertEqual(events[0]['coin'],'ETC')
            self.assertEqual(len(mid['positions']),1 if mode in ('corr','combined') else 2)
            self.assertEqual(events[0]['amount'],750 if mode in ('adaptive','combined') else 1000)
        self.b['BTC'][96].update(low=97.,close=98.)
        self.assertEqual(self.until(seed(self.start,'btc'),1)[0]['blocked'],2)

    def test_missing_and_changed(self):
        s=seed(self.start)
        mid,_=self.until(s,6)
        for bad in (dict(mid,live=True),dict(mid,cash=20),dict(mid,tail=None)):
            with self.assertRaises(ValueError):
                self.until(bad,10)
        self.r['ALGO'][96*BAR]=.002
        with self.assertRaises(ValueError):
            self.until(mid,10)
        self.b['ENA'][98]['time']+=BAR
        with self.assertRaises(ValueError):
            self.until(s,10)

    def test_quarantine(self):
        self.trigger('ENA')
        self.trigger('ICP')
        s,events=advance(seed(self.start),self.b,self.r,{'ENA':[self.start+32*BAR]})
        self.assertEqual(s['blocked'],1)
        self.assertEqual(s['closed'],1)
        self.assertTrue(any(x.get('reason')=='unknown funding' for x in events))
