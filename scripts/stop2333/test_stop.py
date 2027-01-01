import unittest
from unittest.mock import patch
from datetime import date
from minutes import extract
from freeze import payments
from replay import load,price,study,pnl

class TestStop(unittest.TestCase):
    def test_exact(self):
        def bars(c,d):
            start=(date.fromisoformat(d)-date(1970,1,1)).days*86400000
            return [(start+i*60000,'100','110' if i==3 else '109.999') for i in range(1440)]
        with patch('minutes.fetch',bars):
            self.assertEqual(extract(['XUSDT','2023-01-01','100','99'])[2][0],3)
    def test_gap(self):
        with patch('minutes.fetch',return_value=[]):
            self.assertTrue(extract(['XUSDT','2023-01-01','100','99'])[3])
        self.assertEqual(price(100,111,113,115),(115,115))
        self.assertEqual(price(100,112,119,108),(112,119))
    def test_funding(self):
        rates=[[h,8,.01,100] for h in range(0,121,8)]
        self.assertEqual(payments(rates,100,479),0)
        self.assertEqual(payments(rates,100,480),1)
        self.assertEqual(payments(rates,100,7200),15)
        with self.assertRaises(AssertionError): payments(rates[:2]+rates[3:],100,7200)
    def test_cost(self):
        self.assertAlmostEqual(pnl(100,110,1,10),-9.21)
    def test_pairing(self):
        a=load()
        self.assertEqual(len(a),549)
        self.assertTrue((a[~a.hit].hold10==a[~a.hit].stop10).all())
        s=study(a)
        for _,t in s.groupby(['block','rule']):
            self.assertEqual(t.n.nunique(),1)
            self.assertTrue((t.double<t.net).all())
