import unittest
from algo151 import flags,outcome,Q,FIVE,STOP


class Entry(unittest.TestCase):
    def setUp(self):
        self.start=128*Q
        self.bars={i*Q:dict(high=10.,close=9.,volume=1.) for i in range(31,128)}
        self.bars[31*Q]['close']=8.
        self.bars[127*Q].update(high=11.,close=9.)

    def test_completed_only(self):
        self.bars[self.start]=dict(high=50.,close=49.,volume=42.)
        self.assertEqual(flags(self.bars,self.start+FIVE),(1,1))
        self.bars[127*Q].update(high=10.)
        self.assertEqual(flags(self.bars,self.start+FIVE),(0,1))

    def test_volume_gap(self):
        self.bars[31*Q]['volume']=0
        self.assertEqual(flags(self.bars,self.start+FIVE),(1,None))
        del self.bars[127*Q]
        self.assertEqual(flags(self.bars,self.start+FIVE),(None,None))

    def test_reverse(self):
        t=self.start
        prices={t:100,t+Q:120}
        rates={t:.9,t+Q:.01}
        a=outcome(prices,rates,t,t+Q,7,1)
        b=outcome(prices,rates,t,t+Q,7,-1)
        self.assertAlmostEqual(a[-1],20-1.2-.154)
        self.assertAlmostEqual(a[-1]+b[-1],-2*.154)

    def test_missing_settlement(self):
        t=self.start
        with self.assertRaises(ValueError):
            outcome({t-Q:100,t:100},{},t-Q,t,7,1)

    def test_outside_window(self):
        with self.assertRaises(ValueError):
            outcome({STOP-Q:100,STOP:100},{},STOP-Q,STOP,7,1)
        with self.assertRaises(ValueError):
            flags({},STOP+FIVE)
