import unittest
from excess import reprice


class Attribution(unittest.TestCase):
    def setUp(self):
        self.bars=[[100.,100.] for _ in range(61)]
        self.bars[59][1]=112.
        self.rates=[[h,1,0.,100.] for h in range(1,121)]
        self.row=dict(coin='TEST',day='2024-01-01',side=-1,amount=100.,reason='stop',
                      minutes=60,planned=10.21,fees=.21,funding=0.,net=-10.21)

    def test_exact_stop(self):
        self.assertIsNone(reprice(self.row,self.bars,100,self.rates))

    def test_funding_only(self):
        self.rates[0][2]=-.01
        self.rates[1][2]=.04
        self.row.update(funding=-1.,net=-11.21)
        x=reprice(self.row,self.bars,100,self.rates)
        self.assertEqual(x['cause'],'funding')
        self.assertAlmostEqual(x['excess'],1.)

    def test_gap_and_credit(self):
        self.rates[0][2]=.01
        self.bars[60][0]=112.
        self.row.update(funding=1.,fees=.212,net=-11.212)
        x=reprice(self.row,self.bars,100,self.rates)
        self.assertEqual(x['cause'],'stop')
        self.assertAlmostEqual(x['extra_fee'],.002)
        self.assertAlmostEqual(x['excess'],1.002)

    def test_invalid_net(self):
        self.row['net']=-10.31
        with self.assertRaises(ValueError):
            reprice(self.row,self.bars,100,self.rates)

    def test_missing_funding(self):
        with self.assertRaises(ValueError):
            reprice(self.row,self.bars,100,self.rates[1:])
