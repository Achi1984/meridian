import unittest
from report import accepts

class Book(unittest.TestCase):
    def test_alignment(self):
        r=dict(bid_share=.51,buy_share=.55,oi_change=.001)
        self.assertTrue(accepts(r,1,'oi'))
        self.assertFalse(accepts(r,-1,'oi'))
        r['oi_change']=None
        self.assertTrue(accepts(r,1,'buy'))
        self.assertFalse(accepts(r,1,'control'))
        self.assertFalse(accepts(r,1,'oi'))
