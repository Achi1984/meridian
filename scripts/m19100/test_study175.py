import unittest
from study175 import ledger
from history import LOCK


class Combined(unittest.TestCase):
    def test_conflict_and_reuse(self):
        rows=dict(long=[(1,10,.1,.1,'ETH')],short=[(1,10,-.1,-.1,'ETH'),(10,20,.02,.02,'ETH')])
        trades,j,n,blocked=ledger(rows,{},7,'combined')
        self.assertEqual((n,blocked),(2,1))
        self.assertEqual([x['sleeve'] for x in j],['long','short'])
        self.assertAlmostEqual(sum(p for _,p in trades),250*.12/1.0007)

    def test_cap_and_rounding(self):
        rows=dict(algo=[(1,100,.1,.1,1,True)],long=[(1,20,.1,.1,'ADA')],short=[(1,20,.1,.1,'SOL')])
        trades,j,n,blocked=ledger(rows,{1:(10,-.1,.5)},14,'combined')
        self.assertEqual((n,blocked),(3,0))
        self.assertLessEqual(sum(x['size'] for x in j)*1.0014,1000)
        self.assertEqual([x['size'] for x in j if x['sleeve']=='algo'],[240,250])

    def test_lock(self):
        with self.assertRaises(ValueError):
            ledger({'long':[(1,LOCK,.1,.1,'ADA')]},{},7,'long')
