import math
import random
import unittest

import pairs
from sweep import BAR, DAY


def sample(days, paired):
    rng = random.Random(12)
    x = error = 0.
    btc,eth = [],[]
    for i in range(96*days):
        x += rng.gauss(0,.002)
        error = .8*error + rng.gauss(0,.001)
        for out,level in [(eth,x),(btc,(x if paired else 0)+error)]:
            px = 100*math.exp(level)
            o = out[-1]['close'] if out else px
            out.append(dict(time=i*BAR, open=o, high=max(o,px),
                            low=min(o,px), close=px, volume=10))
    return btc,eth,dict(funding={t:.0001 for t in range(0,days*DAY,32*BAR)})


class PairTests(unittest.TestCase):
    def test_stationarity_and_costs(self):
        bars, other, c = sample(10,True)
        a = pairs.run(bars,other,c,c)['LS22']
        stressed = pairs.run(bars,other,c,c,2)['LS22']
        self.assertTrue(a['trades'])
        self.assertLess(stressed['equity'],a['equity'])
        self.assertAlmostEqual(math.prod(1+x for x in a['daily'])*1000,a['equity'])
        for trade in a['trades']:
            self.assertGreaterEqual(trade['entry_time'],4*DAY+BAR)
            self.assertEqual(trade['entry_time']-trade['signal_time'],BAR)
            self.assertLess(math.prod(trade['quantities']),0)
            self.assertGreater(trade['fees'],0)
            self.assertLessEqual(trade['model']['df'],-3.5)
        self.assertIsNone(pairs._fit([1.]*384,[2.]*384))

    def test_causal_and_stopped(self):
        bars,_,c = sample(10,False)
        a = pairs.run(bars,None,c,None)['LS21']
        self.assertIn('ou_timeout',[t['reason'] for t in a['trades']])
        self.assertNotEqual(a['diagnostics']['control']['equity'],a['equity'])
        b,_,c = sample(8,False)
        self.assertEqual(a['daily'][:8],pairs.run(b,None,c,None)['LS21']['daily'])
        self.assertEqual([],pairs.run(b,None,dict(c,stopped=True),None)['LS21']['trades'])

    def test_bad_inputs(self):
        bars, other, c = sample(5,True)
        with self.assertRaises(ValueError):
            pairs.run(bars,other,c,dict(funding={}))
        for b in other:
            b['time'] += DAY
        with self.assertRaises(ValueError):
            pairs.run(bars,other,c,dict(funding={k+DAY:v for k,v in c['funding'].items()}))

    def test_two_leg_settlements_and_risk(self):
        bars, other, c = sample(10,True)
        d = dict(funding={t:-.0002 for t in c['funding']})
        result = pairs.run(bars,other,c,d)['LS22']
        cash = 1000.
        settled = False
        for trade in result['trades']:
            self.assertLessEqual(trade['risk'],cash*.005)
            self.assertNotEqual(trade['reason'],'stop')
            expected = 0.
            for qty, candles, costs in zip(trade['quantities'],(bars,other),(c,d)):
                for t, rate in costs['funding'].items():
                    if trade['entry_time'] < t <= trade['exit_time']:
                        expected += qty*candles[t//BAR]['open']*rate
                        settled = True
            self.assertAlmostEqual(expected,trade['funding'])
            cash += trade['net']
        self.assertTrue(settled)
        self.assertFalse(result['open'])
        self.assertAlmostEqual(cash,result['equity'])
