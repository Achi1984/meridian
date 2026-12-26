import unittest
from study210 import periods,group,account
from marked210 import path,combined
from history import LOCK

class Study(unittest.TestCase):
    def test_window_counts(self):
        for p,n in [('2022-23',12),('2024-26',23)]:
            self.assertEqual(len(list(periods(p))),n)
    def test_half_and_atr(self):
        f={0:dict(b=False,v=False,sigma={'ALGO':.08})}
        rows=account([(1,2,.1,.1,1.)],[],{},7,'algo',f,True,True)
        self.assertEqual(rows,[(2,12.)])
    def test_unrealized(self):
        x=path([(1,3,1000.,0.)],{1:100,2:90,3:100},0.)
        r=combined([x])
        self.assertAlmostEqual(r['marked_dd'],10.)
        self.assertEqual(r['net'],0.)
        with self.assertRaises(ValueError):
            combined([x,{1:(0,0)}])
        with self.assertRaises(ValueError):
            path([],{LOCK:1},0.)
    def test_no_rebalancing(self):
        from panel205 import SYMBOLS
        books={(s,'p',7):[(1,60.)] if i==0 else [] for i,s in enumerate(SYMBOLS)}
        self.assertEqual(group(books,'six','p',7),[(1,10.)])
