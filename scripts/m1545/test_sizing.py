import unittest
from types import SimpleNamespace
import numpy as np
import pandas as pd
from sizing import account, size, STEP

class Sizing(unittest.TestCase):
    def setUp(self):
        self.day='2025-01-03'
        self.entry=pd.Timestamp(self.day,tz='UTC').value//10**6
        self.bars={self.entry-i*STEP:[0,'100',0,0] for i in range(2,99)}

    def test_cutoff(self):
        self.bars[self.entry-STEP]=[0,10000,0,0]
        self.assertEqual(size(self.day,self.bars),(0.,250.))

    def test_invalid(self):
        k=self.entry-98*STEP
        self.bars[k][1]='NaN'
        self.assertTrue(np.isnan(size(self.day,self.bars)[1]))
        del self.bars[k]
        self.assertTrue(np.isnan(size(self.day,self.bars)[1]))

    def test_inverse(self):
        self.bars[self.entry-2*STEP][1]=100*np.exp(.2)
        sigma,n=size(self.day,self.bars)
        self.assertAlmostEqual(sigma,.2/np.sqrt(96))
        self.assertAlmostEqual(n,2.5/sigma)
        self.assertLess(n,250)

    def test_cost_scaling(self):
        row=(SimpleNamespace(entry=100.,exit=90.),np.full((120,4),100.),np.zeros(121),0,0)
        data=[(dict(day=self.day,coin='X',book=row,warnings={'alert':[]},bucket='same'),125.)]
        fixed=account(data,'fixed',7,0,False)[1]
        dyn=account(data,'dynamic',7,0,False)[1]
        self.assertAlmostEqual(dyn['net'],fixed['net']/2)
