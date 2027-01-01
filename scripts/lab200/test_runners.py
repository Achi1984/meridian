import unittest
from runners import BAR, FEE, NOTIONAL, panel, trade, opportunities, summarize


def bar(i, op=100, hi=101, lo=99, close=100):
    return dict(time=i*BAR,open=op,high=hi,low=lo,close=close,volume=1)


class Test(unittest.TestCase):
    def test_scale(self):
        t,_ = trade([bar(0,close=101),bar(1),bar(2)],{BAR:.01},'scale',99,'up')
        self.assertAlmostEqual(t['cost'],2*FEE*NOTIONAL)
        self.assertAlmostEqual(t['funding'],-.005*NOTIONAL)
        self.assertEqual(len(t['fills']),3)

    def test_gap_cancels_add(self):
        t,_ = trade([bar(0,close=101),bar(1,95,96,94,95)],{},'scale',99,'up')
        self.assertEqual(len(t['fills']),2)
        self.assertEqual(t['fills'][-1][-1],95)

    def test_stop_first(self):
        t,_ = trade([bar(0,hi=105,lo=97),bar(1)],{},'partial',99,'up')
        self.assertEqual(t['fills'][-1][-1],98.5)

    def test_partial(self):
        t,_ = trade([bar(0,hi=104),bar(1)],{BAR:.01},'partial',99,'up')
        self.assertAlmostEqual(t['gross'],.01*NOTIONAL)
        self.assertAlmostEqual(t['funding'],-.005*NOTIONAL)
        self.assertEqual(t['reason'],'gap')

    def test_retest(self):
        bars = [bar(0),bar(1)]
        self.assertIsNone(trade(bars,{},'retest',98,'up')[0])
        self.assertEqual(trade(bars,{},'retest',99,'up')[0]['at'],BAR)

    def test_panel(self):
        bars = [bar(i) for i in range(500)]
        bars[96].update(volume=3,high=103,close=102)
        self.assertEqual(len(list(opportunities(bars,97))),1)
        p = panel({'BTC':(bars,{})},97*BAR,500*BAR)
        self.assertEqual(p['trades']['h72'][0]['end'],384*BAR)
        self.assertFalse(p['summary']['h24']['screen'])
        del bars[105]
        with self.assertRaises(ValueError):
            panel({'BTC':(bars,{})},97*BAR,500*BAR)

    def test_stress(self):
        rows = [dict(net=x,cost=1,gross=x+1,funding=0,phase='flat') for x in (4,3,2,1,-1)]
        s = summarize(rows,[10,-1])
        self.assertEqual((s['stress'],s['without3']),(4,0))
        self.assertAlmostEqual(s['dd_pct'],100/1010)
