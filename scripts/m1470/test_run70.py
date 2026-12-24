import unittest
from run70 import evaluate,index_oi


class Filters(unittest.TestCase):
    def setUp(self):
        self.b=[(100,110,100,100,1)]*98
        self.b[96]=(108,110,100,106,1)
        self.q=[10.]*98
        self.buy=[5.]*98

    def test_orders(self):
        args=self.b,self.q,self.buy,{95:.001,97:-.1},97,(100,99)
        keep,features,known=evaluate(*args)
        self.assertTrue(known)
        self.assertEqual(keep,dict(pause=True,exhaust=False,oi=False,accel=True,buy=False,all=False))
        self.assertEqual(features['funding'],.001)
        self.b[97]=(900,900,900,900,1)
        self.buy[97]=10
        self.assertEqual(evaluate(*args)[0],keep)

    def test_unknown(self):
        x=index_oi([('A',1672531200,'30','0')])
        self.assertEqual(x['A',1672531200],(30,None))
        for oi in ((None,10),(10,None)):
            keep,_,known=evaluate(self.b,self.q,self.buy,{95:.01},97,oi)
            self.assertFalse(known)
            self.assertTrue(keep['oi'])

    def test_universe(self):
        row=('A',1672531200,'1','2')
        with self.assertRaises(ValueError):
            index_oi([row,row])
        with self.assertRaises(ValueError):
            index_oi([('A',1796083200,'1','2')])

    def test_all(self):
        self.b[96]=(105,105,101,104,1)
        self.buy[96]=6.
        flags,_,_=evaluate(self.b,self.q,self.buy,{95:-.001},97,(5,5))
        self.assertTrue(all(flags.values()))
