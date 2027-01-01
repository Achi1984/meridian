import unittest
from backtest import *


def row(k,price,tags=(),ticker=None):
    return dict(id=k,cmcRank=k,symbol=ticker or 'K'+str(k),tags=tags,quote={'USD':{'price':price}})


class Test(unittest.TestCase):
    def test_age(self):
        self.assertEqual(list(ages(['bull']*5+['cash','bull'])),[1,2,3,4,5,0,1])

    def test_rank(self):
        before = [row(1,10),row(2,2),row(3,10)]
        now = [row(1,12),row(2,3),row(3,14),row(4,100)]
        self.assertEqual(rank(now,before)[1][3],2)
        self.assertEqual(rank(now,before,True),(0,None))

    def test_tags(self):
        old = [row(1,1),row(2,1),row(3,1)]
        now = [row(1,1),row(2,3,['stablecoin']),row(3,2,['wrapped-tokens'])]
        self.assertEqual(rank(now,old),(0,None))

    def test_ticker(self):
        old = [row(1,1),row(2,1),row(3,1)]
        now = [row(1,1),row(2,3,ticker='K3'),row(3,2)]
        self.assertEqual(rank(now,old),(0,None))

    def test_strict(self):
        a = [row(1,1),row(2,2)]
        self.assertEqual(rank(a,a),(1,None))

    def test_fallback(self):
        w = (2,-3,'ABC',3,10)
        self.assertEqual(decide(w,None),('BTC','missing'))
        self.assertEqual(decide(w,7),('BTC','mismatch'))
        self.assertEqual(decide(w,10),('ABC','eligible'))

    def test_concentration(self):
        self.assertAlmostEqual(concentration([.2,.2,-.1],1),1080)
        self.assertAlmostEqual(concentration([.2,.2,-.1],5),900)

    def test_execution(self):
        d = {'BTC':[(1,1,1)]*len(DAYS)}
        t = MON[0]
        orders = {i:({'BTC':1} if i==t else {}) for i in MON}
        div = {j:j==t+1 for j in range(START,len(DAYS))}
        d['BTC'][t+1]=(2,1,1)
        result,_,_ = replay(d,orders,div,[{'warning':False}]*len(MON),{},0,0,0,False)
        self.assertEqual(result['end'],1500)
        self.assertEqual(result['cuts'],1)
