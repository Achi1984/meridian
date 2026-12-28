import unittest
from decision import report,read,D
from ledger import validate_entries,funding
class Tests(unittest.TestCase):
    def test_receipt(self):
        x=report()['algo']
        self.assertTrue(x['signal_reproduced'])
        self.assertIsNone(x['receipt'])
        self.assertEqual([x['inputs_by_ms'],x['entry_logged_ms']],[240075,1066180])
    def test_size(self):
        x=report()['algo']
        self.assertEqual(x['whole_lots_at_model_price'],957)
        self.assertGreater(D('0.10435')*958*10*D('1.0007'),1000)
    def test_missing(self):
        rows=read('ledger125.json')
        self.assertEqual(len(rows),22)
        self.assertEqual([x['n'] for x in rows if 'time' in x['flags']],[6])
        self.assertEqual([x['n'] for x in rows if 'stop' in x['flags']],[6,16])
        self.assertTrue(all(x['net'] is None for x in rows if x['flags']))
    def test_entries(self):
        rows={(x['symbol'],x['n']):x for x in read('results120.json')}
        validate_entries(rows)
        rows['WLD',1]['early']['price']='0.01'
        self.assertRaises(ValueError,validate_entries,rows)
    def test_funding(self):
        t=1797120000000
        self.assertEqual(funding('WLD',1,1,t,t+1),(0,0))
        pay,n=funding('WLD',1,1,t-1,t)
        self.assertEqual(n,1)
        self.assertEqual(-pay,funding('WLD',-1,1,t-1,t)[0])
    def test_rate_gap(self):
        self.assertRaises(ValueError,funding,'WLD',1,1,1798329599999,1798329600000)
    def test_no_time(self):
        self.assertRaises(ValueError,funding,'WLD',1,1,1,1)
    def test_partial(self):
        a,b,g,h=report()['matrix']
        self.assertEqual(a['case_ids'],[2,3,4])
        self.assertEqual(b['case_ids'],[7,13,17,18])
        self.assertEqual([g['funding'],h['funding']],[None,None])
        self.assertFalse(report()['release'])
