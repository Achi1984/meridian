from pathlib import Path
import sys
import unittest

from consolidate import consolidate, evaluate_case
from test_execution import example
from portfolio131 import report, FORWARD, MIN

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'qf141-sync'))
from sync141 import replay, check
import test_pair


def fixture():
    e,p,books = example()
    e.update(selection='first',phase='technical')
    q = e['windows']['journal']['strict']
    sync = dict(phase='technical',arm=e['arm'],bar=0,model_seen=10,
                position_side=-1,selection='first',status='paired',verified_at=30,
                contracts=2,early=q['early'],late=q['late'],delta=q['net_delta'])
    return e,sync,p,books


class Consolidation(unittest.TestCase):
    def test_empty(self):
        a = report([],{}, {},{},[],[],FORWARD-MIN,FORWARD+MIN)
        s = replay(a,[],[])
        result = consolidate(a,s,{},[],[])
        for p in result['phases'].values():
            self.assertIsNone(p['paired_only'])
            self.assertIsNone(p['portfolio_delta'])
            self.assertTrue(next(iter(p['weeks'].values()))['blocked'])
        s['end'] += MIN
        with self.assertRaises(ValueError):
            consolidate(a,s,{},[],[])

    def test_pair(self):
        c = evaluate_case(*fixture())
        self.assertEqual(c['contracts'],2)
        self.assertEqual(c['effect']['delta'],0)

    def test_wrong_source(self):
        e,s,p,b = fixture()
        s['status']='different_first_book'
        self.assertIsNone(evaluate_case(e,s,p,b)['effect'])

    def test_mismatch(self):
        for k,v in [('contracts',3),('verified_at',31),('phase','forward'),
                    ('delta',1),('selection','no_budget'),('early',{})]:
            e,s,p,b = fixture()
            s[k]=v
            with self.assertRaises(ValueError):
                evaluate_case(e,s,p,b)

    def test_false_alarm_clock(self):
        t = test_pair.Pair()
        t.setUp()
        when = t.event['journal_seen']
        t.event.update(status='false_alarm',journal_seen=None,position_start=0)
        self.assertEqual(check(t.event,t.slots,t.index)['status'],'unverified_journal_clock')
        verified = check(t.event,t.slots,t.index,{('WLD',0):dict(exit_known=when)})
        self.assertEqual(verified['verified_at'],when)
        self.assertEqual(verified['status'],'paired')
