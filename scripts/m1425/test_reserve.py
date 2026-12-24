import unittest
from unittest.mock import patch
from reserve import Replay,policy


class ReserveTest(unittest.TestCase):
    def setUp(self):
        self.b=[(100,103,98,100+j%3,1) for j in range(150)]
        self.bars={c:self.b for c in 'ABCDE'}
        self.rates={c:{100:.001} for c in self.bars}

    def test_policies(self):
        self.assertEqual(policy('switch',True),(1,1000))
        self.assertEqual(policy('switch',False),(-1,1000))
        self.assertEqual(policy('scaled_long',False),(1,500))
        with self.assertRaises(ValueError):
            policy('switch',None)

    def test_short_signed_funding_fees(self):
        a=Replay('short',7)
        self.b[112]=(100,101,99,100,1)
        self.b[113]=(101,101,99,100,1)
        for i in range(97,114):
            a.step(0,i,self.bars,self.rates,{'A':False} if i==97 else {})
        self.assertAlmostEqual(a.cash-4000,-10+1-.0007*2010)
        self.assertEqual(a.summary(),a.summary())

    def test_short_extension(self):
        a=Replay('switch',7)
        self.b[112]=(100,101,95,96,1)
        self.b[129]=(90,101,89,95,1)
        for i in range(97,129):
            a.step(0,i,self.bars,self.rates,{'A':False} if i==97 else {})
            self.assertIn('A',a.open)
        a.step(0,129,self.bars,self.rates,{})
        self.assertAlmostEqual(a.cash-4000,100+1-.0007*1900)
        self.assertEqual(a.summary()['shorts'],1)

    @patch('reserve.veto',return_value=False)
    def test_reserve_and_four_slot_cap(self,_):
        a=Replay('long',7)
        a.step(0,97,self.bars,self.rates,{c:True for c in self.bars})
        self.assertEqual(list(a.open),list('ABCD'))
        self.assertAlmostEqual(a.cash,0)
        self.assertEqual(a.count['capacity'],1)
        self.assertEqual(a.count['clipped'],1)

    def test_correlation(self):
        a=Replay('long',7)
        a.step(0,97,self.bars,self.rates,{'B':True,'A':False})
        self.assertEqual(list(a.open),['A'])
        self.assertEqual(a.count['correlation'],1)
