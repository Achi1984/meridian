import unittest
import pandas as pd
from filters85 import check
from replay85 import size,half,weekly
from study85 import metrics

class Audit(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(size(5,.1,10),5)
        self.assertEqual(size(4.999,.1,10),0)
        self.assertEqual(half(11,.1,10),5)
        self.assertEqual(half(9,.1,10),0)

    def test_invalid(self):
        for v in [0,-1,float('nan'),float('inf')]:
            with self.assertRaises(ValueError): size(10,v,1)

    def test_filters(self):
        row=dict(venue='X',coin='Y',purpose='close',start_ms=8,end_ms=20,
                 published_ms=10,allowed='yes',source='test',step='.1',minimum='.2',
                 maximum='2',min_value='0')
        def valid(t,q=.2,rows=None):
            return check([row] if rows is None else rows,'X','Y',t,'close',q,1)
        self.assertEqual(valid(10),'covered')
        for t in (9,20): self.assertNotEqual(valid(t),'covered')
        for q in (.1,.25,3): self.assertEqual(valid(12,q),'quantity_rejected')
        self.assertNotEqual(valid(12,rows=[row,row]),'covered')
        self.assertNotEqual(valid(12,rows=[]),'covered')

    def test_same_symbol(self):
        f=pd.DataFrame(dict(day=['2024-01-01']*3,coin=['A','A','B'],net=[10,-9,4]))
        r,w=metrics(f)
        self.assertEqual(r['ex1coins'],1)
        self.assertEqual(r['leader'],'B')
        self.assertEqual(r['ex5weeks'],0)

    def test_cutoff(self):
        with self.assertRaises(ValueError): weekly(['2026-12-01'],[1])
