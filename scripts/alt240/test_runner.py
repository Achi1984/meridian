import unittest
from unittest.mock import patch
from runner import advance, engine, BAR, DAY


class Run(unittest.TestCase):
    def setUp(self):
        start = engine.START
        first = start//DAY*DAY-DAY
        self.i = (start-first)//BAR
        self.b = [dict(time=first+i*BAR,open=100,close=100,low=100,high=100,volume=1)
                  for i in range(self.i+18)]
        self.b[self.i-1].update(high=103,close=99,low=98,volume=2)
        self.s = dict(version='V12.73', market='ENA-USDT-SWAP', role='paper',minutes=240,
                      mode='paper',start=start,next=start,initial=1000,cash=1000,equity=1000,
                      position=None,closed=0,net=0,live=False,tail=None)

    def simulate(self,s,n,coin='ENA',btc=None):
        b = self.b[:self.i+n]
        rates = {x['time']:.001 for x in b if not x['time']%(4*BAR)}
        return advance(s,b,rates,1,coin,btc or (lambda:b))

    def test_restart(self):
        for coin in engine.VERSIONS:
            initial = dict(self.s,version=engine.VERSIONS[coin],market=coin+'-USDT-SWAP',
                           role='paper' if coin=='ENA' else 'forward')
            mid,opened = self.simulate(initial,16,coin)
            self.assertEqual(self.simulate(mid,16,coin),(mid,[]))
            end,closed = self.simulate(mid,17,coin)
            self.assertEqual((end,opened+closed),self.simulate(initial,17,coin))
            self.assertAlmostEqual(end['cash'],994.60)
            self.assertEqual(closed[0]['selected'],opened[0]['selected'])
            self.assertEqual(len(closed[0]['paired']),7)
            for r in closed[0]['paired'].values():
                self.assertAlmostEqual(r['net'],-5.4)

    def test_isolation(self):
        for changes in (dict(live=True),dict(role='forward'),dict(minutes=120)):
            with self.assertRaises(ValueError):
                self.simulate(dict(self.s,**changes),17)
        with self.assertRaises(ValueError):
            self.simulate(self.s,17,'ETC')

    def test_resilience(self):
        s,_ = self.simulate(self.s,17)
        with patch('runner.evaluate',side_effect=ValueError):
            other,e = self.simulate(self.s,17,btc=lambda:1/0)
        self.assertEqual(s,other)
        self.assertIsNone(e[-1]['paired'])
        self.assertIsNone(e[-1]['selected'])
