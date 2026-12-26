import unittest
from algo import *
from depth import price
class Research(unittest.TestCase):
    def setUp(self):
        self.b=[dict(time=START+i*STEP,open=100,low=100,high=100,close=100,volume=100) for i in range(180)]
    def test_long_and_short(self):
        self.b[99].update(high=102,close=99,volume=150)
        self.b[120].update(low=98,close=101,volume=150)
        self.assertEqual(candidates(self.b),{100:1,121:-1})
    def test_buy(self):
        self.assertEqual(select({1:1,2:-1,3:1,4:-1},[.5,.5,.5,np.nan],[.501,.499,.5,.2]),{1:1,2:-1})
    def test_lag(self):
        for lag in (0,1,5,15):
            t=self.b[100]['time']
            q={t:{t+j*60000:100 for j in range(256)}}
            _,ts=simulate(self.b,{}, {100:1,101:1},START,START+180*STEP,'long',7,'test',lag,q)
            self.assertEqual(len(ts),1)
            self.assertEqual(ts[0]['entry'],t+lag*60000)
            self.assertEqual(ts[0]['exit']-ts[0]['entry'],240*60000)
    def test_funding(self):
        self.assertRaises(ValueError,simulate,self.b,{}, {112:1},START,START+180*STEP,'long',7,'test')
        _,trades=simulate(self.b,{START+128*STEP:.01},{112:1,128:-1},START,START+180*STEP,'both',7,'test')
        self.assertEqual([x['funding'] for x in trades],[-10,0])
    def test_partial(self):
        _,trades=simulate(self.b,{}, {112:1},START,START+180*STEP,'long',7,'test',price_only=True)
        self.assertEqual(trades[0]['missing'],1)
    def test_depth(self):
        self.assertEqual(price([[2,1],[3,5]],4),2.75)
        self.assertRaises(ValueError,price,[[1,1]],2)
    def test_lock(self):
        self.assertRaises(ValueError,guard,1798758000000)
