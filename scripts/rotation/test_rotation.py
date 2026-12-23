import unittest
from datetime import date,timedelta
from study import COINS, Gap, features, votes, outcome, stats, passed, LAST


class TestRotation(unittest.TestCase):
    def setUp(self):
        self.d = date(2024,1,1)
        self.t = (self.d-date(1970,1,1)).days*86400
        self.data = {self.d+timedelta(days=i):{} for i in range(-9,2)}
        self.now = self.data[self.d]
        self.after = self.data[self.d+timedelta(days=1)]
        for i in (0,-7):
            self.data[self.d+timedelta(days=i)].update({c+'_ref':100 for c in COINS})
        self.data[self.d-timedelta(days=2)].update(share=50,proxy=90,stable=200)
        self.data[self.d-timedelta(days=9)].update(share=49,proxy=100,stable=190)
        self.data[self.d-timedelta(days=1)].update(BTC_oi=70)
        self.now.update(BTC_ref=102,BTC_oi=71,BTC_enter=100,BTC_rates=f'{self.t+57600}:8:-0.001')
        self.after.update(BTC_exit=101,BTC_mark=110,
                          BTC_rates=f'{self.t+86400}:8:0.001|{self.t+115200}:8:0.001')

    def test_vote_direction(self):
        f = features(self.data,self.d,'BTC')
        self.assertEqual(votes(f,1,'share'),'111111')
        self.assertEqual(votes(f,-1,'share'),'000010')
        self.assertEqual(votes(f,1,'proxy'),'011111')

    def test_alt(self):
        self.now.update(ETH_ref=103,ETH_oi=71,ETH_rates=self.now['BTC_rates'])
        self.data[self.d-timedelta(days=1)].update(ETH_oi=70)
        self.assertEqual(votes(features(self.data,self.d,'ETH'),1,'share'),'011111')

    def test_neutral(self):
        self.assertEqual(votes(dict.fromkeys('share ratio strength stable interest funding'.split(),0),-1,'share'),'000001')

    def test_timing(self):
        f = features(self.data,self.d,'BTC')
        self.after.clear()
        self.now['BTC_rates']+=f'|{self.t+72000}:8:0.003'
        self.now.update(BTC_enter=8000,share=0,stable=0)
        self.assertEqual(features(self.data,self.d,'BTC'),f)

    def test_gaps(self):
        self.now['BTC_oi']=None
        with self.assertRaises(Gap):
            features(self.data,self.d,'BTC')
        self.after['BTC_rates']=''
        with self.assertRaises(Gap):
            outcome(self.data,self.d,'BTC')

    def test_fees(self):
        gross,cost,paid = outcome(self.data,self.d,'BTC')
        self.assertAlmostEqual(gross,10)
        self.assertAlmostEqual(cost,2.01)
        self.assertAlmostEqual(paid,1.10)

    def test_multiple_settlements(self):
        z = self.t+86400
        self.now.update(BTC_rates=f'{z-14400}:2:0.1|{z-7200}:2:-0.001',BTC_mark22=100)
        self.after.update(BTC_rates=f'{z}:2:0.001|{z+7200}:2:0.002|{z+14400}:2:0.1',
                          BTC_mark02=120)
        self.assertAlmostEqual(outcome(self.data,self.d,'BTC')[2],2.5)
        del self.after['BTC_mark02']
        with self.assertRaises(Gap):
            outcome(self.data,self.d,'BTC')

    def test_dd_trim(self):
        r = stats([dict(net=x,stress=-x-10) for x in [-2,1,7,-4,1,0]])
        self.assertEqual((r['dd'],r['ex5'],r['double_ex5']),(4,-4,-17))
        self.assertIsNone(stats([])['net'])

    def test_hurdle(self):
        s=dict(n=30,net=1,double_ex5=.01,total=30,dd=5)
        self.assertTrue(passed(s,dict(total=29,dd=5)))
        self.assertFalse(passed(s,s))
        self.assertFalse(passed(dict(s,n=29),dict(total=29,dd=5)))
        self.assertLess(LAST+timedelta(days=1),date(2027,1,1))
