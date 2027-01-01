import unittest
from detector import DAY, STEP, Detector, consume
from replay import inputs, scan, trades, check

class TestDetector(unittest.TestCase):
    def test_strict(self):
        d=Detector(0)
        self.assertEqual([d.btc(i*DAY,x) for i,x in enumerate([10]*20+[10,11,11,9])][-4:],[0,1,1,-1])

    def test_missing_and_late(self):
        d=Detector(0)
        with self.assertRaises(ValueError):
            d.close(0,1,1,1,1,1,0)
        for t in [-1,60]:
            with self.assertRaises(ValueError):
                d.close(-STEP,1,1,1,1,1,t-STEP)
        with self.assertRaises(ValueError):
            list(consume(0,['{"kind":"order"}']))

    def test_duplicate(self):
        d=Detector(DAY)
        d.close(0,1,1,1,1,1,0)
        for t in [0,2*STEP]:
            with self.assertRaises(ValueError):
                d.close(t,1,1,1,1,1,t)

    def test_day_boundary(self):
        d=Detector(0)
        for t in range(-21,0):
            d.btc(t*DAY,10 if t<-1 else 11)
        for t in range(-96*STEP,0,STEP):
            d.close(t,1,1,1,1,1,t)
        self.assertTrue(d.close(0,1.02,1.03,1,1,2,1)['eligible'])
        d.btc(0,9)
        self.assertIsNone(d.close(STEP,1.02,1.05,1,1,2,STEP))
        self.assertEqual(d.regime,-1)

    def test_replay(self):
        day,m,bars,f=inputs(2026)
        check(trades(2026,day,m,bars,f))
        early=scan(2026,day,bars.iloc[:6000])[0]
        self.assertEqual(early,scan(2026,day,bars)[0][:len(early)])
