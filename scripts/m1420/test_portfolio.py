import unittest
from portfolio import Account, benchmarks, changes, size, veto


class PortfolioTests(unittest.TestCase):
    def setUp(self):
        self.b=[(100,103,98,100+j%3,1) for j in range(150)]
        self.bars={'X':self.b,'Y':self.b}
        self.rates={'X':{100:.001},'Y':{}}

    def test_sizing(self):
        self.assertEqual(size([0]*96,50000),500)
        self.assertEqual(size([0]*96,500000),1000)
        self.assertAlmostEqual(size([.01]*96,500000),50/(.01*96**.5))

    def test_correlation(self):
        a=changes(self.b,97)
        self.b[97]=(50,50,50,50,12)
        self.assertEqual(a,changes(self.b,97))
        self.assertTrue(veto(a,a))
        self.assertFalse(veto(a,[-x for x in a]))
        self.assertTrue(veto(a,[0]*96))

    def test_order_and_settlement(self):
        account=Account('test','fixed',7)
        account.step(0,97,self.bars,self.rates,{},['Y','X'])
        self.assertEqual(list(account.open),['X'])
        self.assertEqual(account.count['correlation'],1)
        for i in range(98,130):
            account.step(0,i,self.bars,self.rates,{},[])
        self.assertAlmostEqual(account.summary()['net'],-2.4)

    def test_cash_and_capacity(self):
        a=Account('test','fixed',7)
        a.cash=600
        a.step(0,97,self.bars,self.rates,{},['X','Y'])
        self.assertAlmostEqual(a.cash,0)
        self.assertEqual(a.count['clipped'],1)
        self.assertEqual(a.count['capacity'],1)

    def test_signal_is_lagged(self):
        b=[(100,101,99,100,1)]*150
        b[96]=(100,102,100,102,1)
        self.assertEqual(list(benchmarks(b)),[('Donchian20',97),('SMA20_50',97)])

    def test_no_early_extension(self):
        self.b[112]=(101,104,101,104,1)
        a=Account('test','fixed',7)
        for i in range(97,129):
            a.step(0,i,self.bars,self.rates,{},['X'] if i==97 else [])
            self.assertIn('X',a.open)
        a.step(0,129,self.bars,self.rates,{},[])
        self.assertFalse(a.open)
