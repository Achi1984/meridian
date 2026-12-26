import unittest,csv
from compare import bounds,sample,inputs,Path
class Compare(unittest.TestCase):
    def setUp(self):
        self.t=1796575500000
        a,b=bounds(self.t)
        self.rows=[dict(time=k,open_interest=k-a+1) for k in range(a,b+1,300)]
    def test_exact(self):self.assertEqual(sample(self.rows,self.t),(1,14401))
    def test_gap(self):
        with self.assertRaises(ValueError):sample(self.rows[1:],self.t)
    def test_duplicate(self):
        with self.assertRaises(ValueError):sample(self.rows*2,self.t)
    def test_lock(self):
        with self.assertRaises(ValueError):bounds(1798758000000)
    def test_export(self):
        with Path(__file__).with_name('pairs.csv').open() as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len([x for x in rows if x['exchange']=='Gate']),len(inputs()))
        for x in rows:
            change=float(x['last'])/float(x['first'])-1
            self.assertAlmostEqual(change,float(x['change']))
            self.assertEqual(int(x['same_gate']),int((float(x['binance'])>0)==(change>0)))
