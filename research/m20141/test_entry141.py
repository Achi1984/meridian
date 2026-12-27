import unittest
from entry141 import decision, diagnostics, stress


class Protocol(unittest.TestCase):
    def test_strict(self):
        for a,b,expected in [(0,.1,False),(-.01,-.01,False),(-.01,-.02,False),
                             (-.01,0,True),(.01,.02,False)]:
            def lookup(symbol,t):
                self.assertEqual(t,1800000)
                return a,0,b,a-b,1
            self.assertEqual(decision(lookup,'ADA',2700000)['blocked'],expected)

    def test_missing(self):
        for f in (None,(0,0,float('nan'),0,1)):
            x=decision(lambda *_:f,'ETH',2700000)
            self.assertTrue(x['missing'] and x['blocked'])

    def test_group_before_ranking(self):
        rows=[dict(sleeve='algo',symbol='ALGO',entry=i,pnl=p)
              for i,p in enumerate([8,7,6,5,4,3,-2])]
        rows.append(dict(rows[0],pnl=-10))
        self.assertEqual(stress(rows),-4)

    def test_empty_veto(self):
        rows=[dict(era='early',entry=1645402500000,base='fixed',bp=7,blocked=False,missing=False,net=5)]
        for x in diagnostics(rows):
            self.assertIsNone(x['precision_pct'])
            self.assertIsNone(x['recall_pct'])
            self.assertEqual(x['direct'],0)
