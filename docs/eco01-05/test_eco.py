import unittest
from pathlib import Path
import tempfile
from audit import lag, flows, intersection, LIMIT, summary, review, same
from independent import pinned

class Ledger(unittest.TestCase):
    def test_limit(self):
        for a,b in [(1,LIMIT),(2,1),(True,1),(0,3)]:
            with self.assertRaises(ValueError):lag(a,b)
        self.assertEqual(lag(1,60001),1)
    def test_overlap(self):
        self.assertEqual(intersection({1,2},{2,3}),[1,3,1/3])
        with self.assertRaises(ValueError):intersection(set(),set())
    def test_funding(self):
        row=dict(branch='fixture',reported_cost_usdt=2,reported_funding_usdt=-1)
        self.assertEqual(flows(dict(row,family='mr'),{})[1],-1)
        self.assertEqual(flows(dict(row,family='basket'),{})[1],1)
    def test_journal(self):
        row=dict(branch='fixture',reported_cost_usdt=None,closed=1,open=0,
                 family='single',total_net_usdt=6)
        c=['fixture','paper',1,0,9,2,-1,6]
        self.assertEqual(flows(row,{'fixture':c})[:2],(2,-1))
        for patch in (dict(open=1),dict(closed=2),dict(total_net_usdt=7)):
            with self.assertRaises(ValueError):flows(row|patch,{'fixture':c})
    def test_bad_amount(self):
        for n in (float('nan'),float('inf'),.0001):
            with self.assertRaises(ValueError):same(n,0)
    def test_headroom(self):
        s=summary([dict(lag=3,net=1,turnover=200)])
        self.assertEqual(s['headroom_bp'],50)
    def test_changed_input(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'costs.csv'
            p.write_text('{}')
            with self.assertRaises(ValueError):pinned(p,'0'*64)
            with self.assertRaises(ValueError):review(Path(t))
