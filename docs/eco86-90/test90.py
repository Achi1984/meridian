import unittest
from control import *
class Audit(unittest.TestCase):
    def test_book(self):
        q=quote()
        self.assertTrue(q['seen']+1000<q['ts']<q['receipt']<int(q['print_ts']))
        self.assertIsNone(q['fill'])
    def test_clock(self):
        self.assertTrue(all(x['minimum_ms']+x['remaining_ms']+x['command_to_print_ms']==x['total_ms'] for x in timing()['rows']))
    def test_ledger(self):
        a=load('raw90/report.json')
        a['accounts'][0]['closed']+=1
        with self.assertRaises(ValueError):update(a)
    def test_period(self):
        a=load('raw90/report.json')
        a['as_of_ms']=1798758000000
        with self.assertRaises(ValueError):update(a)
    def test_position(self):
        p=update(load('raw90/report.json'))['positions']
        self.assertEqual(len(p),4)
        self.assertEqual(sum(len(x[1]) for x in p),5)
    def test_gold(self):
        self.assertGreater(gold()['active_multiple'],10)
        self.assertTrue(all(x['actual_funding'] is None for x in gold()['rows']))
    def test_overlap(self):
        a=overlap()
        self.assertEqual(a['distinct']+sum(len(v)-1 for _,_,v in a['shared']),73)
        self.assertEqual(a['peak']['ALGO'],6)
