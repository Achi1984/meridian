from research import *
from paper_check import choose,allowed,LOCK
import unittest
class Test(unittest.TestCase):
    def setUp(self):
        self.b=[dict(open=100,close=100) for _ in range(481)]
        self.b[239]['close']=101
    def test_strict(self):
        a=decision(self.b,[10,9,10,9,8,7],5)
        self.assertEqual(set(a.values()),{240})
        b=decision(self.b,[10,9,11,11,10,8],2)
        self.assertEqual((b['both'],b['accel'],b['turn'],b['oi_exit'],b['price_exit']),(240,480,480,360,300))
    def test_no_future(self):
        a=decision(self.b,[10,11,12,13,14,15],3)
        self.b[300]['close']=999
        b=decision(self.b,[10,11,12,8,9,10],3)
        self.assertEqual(a['both'],480)
        self.assertEqual(a['accel'],240)
        self.assertEqual(a['price_exit'],b['price_exit'])
        self.assertEqual(b['oi_exit'],300)
    def test_year(self):
        self.assertTrue(allowed(LOCK-495*M))
        self.assertFalse(allowed(LOCK-480*M))
        with self.assertRaises(ValueError):allowed(LOCK)
        self.assertEqual(year(1704067200000-1),2023)
        self.assertEqual(year(1704067200000),2024)
    def test_stale(self):
        t=1704067200000
        for obs in (None,(t+234*M,11),(t+235*M,math.nan),(t+235*M,0)):
            self.assertEqual(choose(100,99,101,t,t+240*M,(t-5*M,10),obs),240)
