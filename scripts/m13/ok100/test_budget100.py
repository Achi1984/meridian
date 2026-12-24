import unittest
import pandas as pd
from budget100 import cap


def run_cases(rows, partial_price=1):
    frame = pd.DataFrame(rows,columns=['venue','day','lots','minutes','partial'])
    frame['coin']='X'
    frame['step']=1
    frame['day']=['2025-01-%02d'%day for day in frame.day]
    raw={(r.venue,'X',r.day):({0:1,720:partial_price},None,None) for r in frame.itertuples()}
    return {k[0]:n for k,n in cap(frame,raw).items()}


class BudgetTest(unittest.TestCase):
    def test_equal_start(self):
        rows=[('OKX',1,20,300,None),('Binance',1,30,1,None)]
        expected={'OKX':10,'Binance':15}
        self.assertEqual(run_cases(rows),expected)
        self.assertEqual(run_cases(rows[::-1]),expected)

    def test_leave_dust(self):
        self.assertEqual(run_cases([('OKX',1,5,300,None),('Binance',1,25,5,None)]),
                         {'OKX':0,'Binance':20})

    def test_no_reduction_without_overlap(self):
        self.assertEqual(run_cases([('OKX',1,30,1440,None),('Binance',2,27,45,None)]),
                         {'OKX':30,'Binance':27})

    def test_residual(self):
        rows=[('OKX',1,19,1441,None),('Binance',2,12,100,None)]
        self.assertEqual(run_cases(rows),{'OKX':19,'Binance':6})
        self.assertEqual(run_cases([('OKX',1,29,1441,None),rows[1]]),{'OKX':29,'Binance':0})

    def test_partial(self):
        rows=[('OKX',1,20,1441,720),('Binance',2,24,1,None)]
        self.assertEqual(run_cases(rows),{'OKX':20,'Binance':15})
        self.assertEqual(run_cases(rows,.4),{'OKX':20,'Binance':5})

    def test_future_partial_ignored(self):
        self.assertEqual(run_cases([('OKX',1,20,2000,1500),('Binance',2,10,5,None)]),
                         {'OKX':20,'Binance':5})
