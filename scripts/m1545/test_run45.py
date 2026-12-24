import unittest
from run45 import Q,H,signal,value,volumes,move

class Timing(unittest.TestCase):
    def test_notional(self):
        self.assertEqual(value([0,0,'BUY','2.1','10']),21.)
        self.assertEqual(value([0,0,'SELL','2.1','10']),0.)

    def test_receipt(self):
        t=10*H
        data={('x',t-H):[[t-10,t*1000000,'BUY',1,12]],('x',t-4*H):[]}
        self.assertEqual(volumes(data,'x',t)['warn'],0)
        self.assertEqual(volumes({},'x',t)['hours'],0)

    def test_last_close(self):
        self.assertAlmostEqual(move({0:100,12*Q:105,13*Q:999},14*Q-1),.05)

    def test_lag(self):
        t=5*H
        bars={i*Q:[1,100,10,6] for i in range(21)}
        bars[t-Q][1]=105
        oi={t-Q:99,t-Q-3*H:100,t:999}
        rates=[(0,0,-.01,100),(300,1,.01,100)]
        self.assertTrue(signal(bars,oi,rates,0,t)['aggressive'])
        self.assertFalse(signal(bars,oi,rates,0,t+1)['warn'])
        self.assertIsNone(signal(bars,oi,rates,0,3*H))

    def test_artifacts(self):
        import pandas as pd
        a=pd.read_csv('events.csv')
        events=a[a.event]
        self.assertTrue(((events.first_ms-events.cut_ms)==events.lead*60000).all())
        self.assertTrue(((events.first_ms-events.bin_ms)>=0).all())
        self.assertTrue(((events.first_ms-events.bin_ms)<Q).all())
        self.assertFalse(a.duplicated(['coin','bin_ms','lead']).any())
        self.assertTrue(a.loc[a.aggressive,'warn'].all())
        self.assertEqual(len(pd.read_csv('venues.csv')),21)
        self.assertEqual(len(pd.read_csv('size_runs.csv')),18)
