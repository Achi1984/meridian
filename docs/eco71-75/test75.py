import unittest,json,csv
from review75 import ROOT,D,build,run,stamp
from verify72 import reconcile

class Audit(unittest.TestCase):
    def setUp(self):
        self.report=json.loads((ROOT/'current75/report.json').read_bytes(),parse_float=D)
        self.old=list(csv.DictReader((ROOT/'input/costs.csv').read_text(encoding='utf-8-sig').splitlines()))
        self.a=self.report['accounts'][0]
    def reject(self):
        with self.assertRaises(ValueError):
            reconcile(self.report,self.old)
    def test_net(self):
        self.a['total_net_usdt']+=1
        self.reject()
    def test_capital(self):
        self.a['initial_usdt']+=1
        self.reject()
    def test_count(self):
        self.a['closed']+=1
        self.reject()
    def test_missing(self):
        next(a for a in self.report['accounts'] if a['family']=='maker')['reported_cost_usdt']=None
        self.reject()
    def test_duplicate(self):
        self.old[1]=self.old[0]
        self.reject()
    def test_time(self):
        self.report['as_of_ms']=1798758000000
        self.reject()
        with self.assertRaises(ValueError):stamp(1798758000000)
    def test_sign(self):
        for a,b in zip(self.report['accounts'],run()['rows']):
            if a['reported_funding_usdt'] is not None:
                self.assertEqual(b['funding_cashflow'],a['reported_funding_usdt']*(1 if a['family']=='mr' else -1))
    def test_inventory(self):
        rows=build()
        self.assertEqual(len(rows),116)
        self.assertEqual(sum(r[0]=='01 Paper' for r in rows),20)
        self.assertTrue(any(r[8] is None for r in rows))
        self.assertEqual(run()['matched_extract'],14)
