import unittest
from unittest.mock import patch

from research90 import entries, paired, trend_exit, without, summarize


class Study(unittest.TestCase):
    def setUp(self):
        self.b = [dict(open=100+i,close=101+i,time=i*900000) for i in range(99)]

    def test_equal_lockout(self):
        with patch('research90.signal',return_value=True):
            self.assertEqual(list(entries(self.b,100,292)),[100])
            self.assertEqual(list(entries(self.b,100,293)),[100,196])
        with self.assertRaises(ValueError):
            dict(paired(self.b,{},3))

    def test_strength_and_cap(self):
        self.assertEqual(trend_exit(self.b,{},0),96)
        for k in range(16,32):
            self.b[k]['close']=116.
        self.assertEqual(trend_exit(self.b[:32],{},0),32)
        self.b[32]['open']=91.
        self.assertAlmostEqual(dict(paired(self.b,{},0))['trend']['net'],-91.337)

    def test_volatility(self):
        self.b[7]['close']=200.
        self.assertEqual(trend_exit(self.b,{},0),16)

    def test_cost_and_funding(self):
        rates={self.b[k]['time']:.001 for k in (0,16,32,33)}
        row=dict(paired(self.b,rates,0))[480]
        self.assertAlmostEqual(row['funding'],2.48)
        self.assertAlmostEqual(row['cost'],1.624)
        self.assertAlmostEqual(row['net'],320-2.48-1.624)
        self.assertAlmostEqual(row['stress'],320-2.48-2*1.624)
        self.assertEqual(trend_exit(self.b,{self.b[15]['time']:.2},0),16)
        self.assertEqual(trend_exit(self.b,{self.b[16]['time']:.2},0),96)

    def test_concentration(self):
        self.assertEqual(without([1,1,-2],3),-2)
        self.assertEqual(without([9,8,7,5,-2],3),3)
        self.assertEqual(without([-5,-1],1),-6)
        self.assertIsNone(summarize('nil','late',480,[])['mean_min'])
