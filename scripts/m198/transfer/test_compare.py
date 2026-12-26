from compare import *
import unittest
class Tests(unittest.TestCase):
    def setUp(self):
        self.b=[dict(time=START+i*STEP,close=100,open=100) for i in range(60)]
    def test_slope(self):
        self.b[15]['close']=101
        self.assertEqual(duration(self.b,0,100,True),32)
        self.assertEqual(duration(self.b,0,100,None),None)
        self.assertEqual(duration(self.b,0,100,False),16)
        self.b[13]['close']=101
        self.assertEqual(duration(self.b,0,100,None),16)
    def test_slot(self):
        rows=[(0,100,32),(16,100,16)]
        self.assertEqual(account('TEST',self.b,{},rows,'wait',7)[0]['trades'],2)
        self.assertEqual(account('TEST',self.b,{},rows,'oi',7)[0]['trades'],1)
    def test_fees(self):
        a,_=account('TEST',self.b,{START:.9,START+STEP:.001},[(0,100,16)],'oi',7)
        self.assertAlmostEqual(a['net'],-2.4)
    def test_lock(self):
        with self.assertRaises(ValueError):minute('TEST',1798758000000)
