import unittest
from confirmation155 import _flags,START,STEP
from history import LOCK


class Checkpoints(unittest.TestCase):
    def setUp(self):
        self.row=dict(t=START+9*STEP,price=10.,first=60)
        self.market={s:{8:100.,16:101.} for s in ('BTC','ETH')}
        self.okx={16:{'close':11.}}
        self.bars=dict(close={10:4.,12:5.},volume=[0.]*11+[10.,30.],buy=[0.]*11+[0.,21.])

    def result(self):
        return _flags(self.row,self.bars,self.okx,self.market)

    def test_exact_bars(self):
        self.assertEqual(self.result(),(True,True))
        self.bars['buy'][12]=20.
        self.assertEqual(self.result(),(False,True))

    def test_strict_prices(self):
        self.bars['close'][12]=4.
        self.market['BTC'][16]=100.
        self.assertEqual(self.result(),(False,False))

    def test_independent(self):
        self.row['first']=None
        self.bars={}
        self.assertEqual(self.result(),(False,True))
        self.okx[16]['close']=10.
        self.assertEqual(self.result(),(False,False))

    def test_lock(self):
        self.row['t']=LOCK
        with self.assertRaises(ValueError):
            self.result()
