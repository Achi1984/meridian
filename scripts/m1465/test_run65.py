import unittest
from run65 import ret,flags,allowed,Desk,Position


class Timing(unittest.TestCase):
    def test_return(self):
        bars=[(0,0,0,100)]*98
        bars[96]=(0,0,0,110)
        bars[97]=(0,0,0,800)
        self.assertAlmostEqual(ret(bars,97),.1)
        with self.assertRaises(ValueError):
            ret(bars,96)

    def test_equal(self):
        self.assertEqual(flags(.02,.02,-.01),dict(btc=False,eth=True,both=False))
        self.assertTrue(flags(-.01,-.02,-.03)['both'])

    def test_quality(self):
        for enter in (True,False):
            for held in (True,False):
                self.assertEqual(allowed('quality',enter,held),enter and not held)
                self.assertTrue(allowed('switch',enter,held))

    def test_same_coin(self):
        a=Desk('quality',7)
        a.cash=2999.3
        a.open['A']=Position((0,100,'A'),200,1000,'2025-01')
        a.extended.add('A')
        b={'A':[(100+i,100+i,100+i,100+i,1) for i in range(180)],
           'BTC':[(1,1,1,1,1)]*180}
        a.step(0,135,b,{'A':{}},{'A':dict(both=True,week='2025-01')},b['BTC'])
        self.assertEqual(a.count['switches'],0)
        self.assertEqual(a.open['A'].key[1],100)

    def test_quality_rotation(self):
        desk=Desk('quality',7)
        desk.cash=2999.3
        desk.open['A']=Position((0,100,'A'),100,1000,'2025-01')
        desk.extended.add('A')
        # A and B have identical one-bar returns except a small drift.
        def candles(drift):
            return [(v,v,v,v,1) for i in range(180)
                    for v in [100*(1+drift)**i*(1+.01*(i%2))]]
        b={'BTC':candles(0),'A':candles(-.001),'B':candles(.001)}
        desk.step(0,135,b,{'A':{},'B':{}},{'B':dict(both=True,week='2025-01')},b['BTC'])
        self.assertEqual(list(desk.open),['B'])
        self.assertEqual(desk.count['switches'],1)
