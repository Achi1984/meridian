import unittest
from collections import Counter
from types import SimpleNamespace
import numpy as np
from study import selector, bootstrap

class Tests(unittest.TestCase):
    def setUp(self):
        self.batch=[SimpleNamespace(coin=k,day=1,depth=v) for k,v in zip('DCBAE',[5,8,8,0,None])]
        self.f={(c,1):v for c,v in zip('DCBAE',[(1,-1),(0,-1),(1,0),(None,1),(1,float('nan'))])}

    def test_depth(self):
        r=selector(self.f,True,False)(self.batch,Counter())
        self.assertEqual(''.join(s.coin for s in r),'BCDAE')

    def test_filter(self):
        b=Counter()
        r=selector(self.f,False,True)(self.batch,b)
        self.assertEqual([s.coin for s in r],['B','C'])
        self.assertEqual(b,{'missing':2,'squeeze':1})

    def test_paired(self):
        a,b=bootstrap([np.arange(13),np.arange(13)+2])
        self.assertTrue(np.all(b-a==26))
