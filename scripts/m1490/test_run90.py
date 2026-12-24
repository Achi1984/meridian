import unittest
from types import SimpleNamespace
import numpy as np
from run90 import eligible,path,simulate,trim,pd

def row(c='A',d='2023-01-01',price=100):
    return (SimpleNamespace(coin=c,day=d,entry=100,exit=price,age=30,momentum=1,
                            phase='flat',funding=-.01,oi=.01),
            np.full((120,4),100.),np.zeros(121))

class Tests(unittest.TestCase):
    def test_signals(self):
        r=row()[0]
        self.assertEqual([eligible(r,k) for k in ('momentum','pause','aligned','stop','guard')],[1,0,0,-1,0])
        r.phase='up'
        self.assertEqual(eligible(r,'aligned'),1)
        r.oi=float('nan')
        self.assertEqual(eligible(r,'guard'),0)

    def test_cash(self):
        rows=[row('A',price=420)]+[row(c,'2023-01-06') for c in 'BCD']
        z,s=simulate(rows,'raw')
        self.assertEqual(list(z.coin),['A','B'])
        self.assertEqual(s['cash_skips'],2)

    def test_slots(self):
        z,s=simulate([row(c) for c in 'AABCDE'],'raw')
        self.assertEqual(len(z),4)
        self.assertEqual(s['capacity_skips'],2)

    def test_gap_funding(self):
        r,b,f=row()
        b[4]=120
        f[4:]=2
        f[5:]=5
        gross,ratio,t,paid=path(r,b,f,-1,True)
        self.assertEqual((ratio,t,paid),(1.2,4,-2))
        self.assertAlmostEqual(gross[-1],-198)

    def test_trim(self):
        self.assertEqual(trim(pd.Series([-3,1,2,3,4,5,6])),-2)

    def test_omit(self):
        z,_=simulate([row(),row('B','2025-01-01')],'stop',omit=True)
        self.assertEqual(len(z),1)
