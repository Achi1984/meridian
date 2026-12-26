import unittest
from compare import signals, simulate, summary, features, STEP, test

def sample(n=140):
    return [dict(time=i*STEP,open=100.,high=101.,low=99.,close=100.,volume=100.) for i in range(n)]

class Checks(unittest.TestCase):
    def test_signal(self):
        b=sample()
        b[99].update(high=102.,close=99.,volume=150.)
        self.assertEqual(signals(b),[100])
        b[100]['volume']=0
        self.assertEqual(signals(b),[100])
        b[99]['volume']=149
        self.assertEqual(signals(b),[])
    def test_entry_excluded_exit_included(self):
        b=sample()
        t=simulate(b,{100*STEP:.02,116*STEP:.001},[100],1)[0][0]
        self.assertAlmostEqual(t['net'],-2.4)
    def test_conflict(self):
        a,d,p=simulate(sample(),{},[100,101,115,116,132],1)
        self.assertEqual([x['i'] for x in a],[100,116])
        self.assertEqual(p,1)
        self.assertAlmostEqual(d,1-.9986**2)
    def test_cost(self):
        a=simulate(sample(),{},[100],2)[0]
        self.assertAlmostEqual(a[0]['fee'],2.8)
        self.assertAlmostEqual(summary(a,0,0)['no3'],-2.8)
    def test_missing(self):
        self.assertIsNone(features(sample(),{},100)['trend7'])
        self.assertFalse(test([], 'vol', 0, STEP*10)['tested'])
    def test_no_future(self):
        b=sample(1000)
        x=features(b,{},900)
        b[900]['close']=10000
        self.assertEqual(x,features(b,{900*STEP:.001},900))
