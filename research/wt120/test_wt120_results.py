import csv,hashlib,unittest
from pathlib import Path
from attribution import split
from uncertainty import estimate


class Ledger(unittest.TestCase):
    def setUp(self):
        with open('results.csv') as f:
            self.data={(x['group'],x['period'],x['rule']):x for x in csv.DictReader(f)}

    def test_hashes(self):
        for name,digest in [
             ('results.csv','2fd438e748409fc9ca29a4caae21d4c2da287977d481243700bda4a2804fc18f'),
             ('inputs.json','3efd17901e84e4d8d80193d2ff478cd48de9794a78d88aceb41a01d1f3f4911c'),
             ('pairs.json','ede965e6345ade4b2bf647b88f5d94e292e5e9b00c34c0a1edb736aaa7a33e15')]:
            self.assertEqual(hashlib.sha256(Path(name).read_bytes()).hexdigest(),digest)

    def test_counts(self):
        self.assertEqual(len(self.data),216)
        for (s,y,k),r in self.data.items():
            self.assertEqual(int(r['candidates']),sum(int(r[key]) for key in ('blocked','excluded','misses','trades')))
            if k.startswith('pair_') and k.endswith('_active'):
                other=self.data[s,y,k.replace('active',k.split('_')[1])]
                for key in ('blocked','excluded','candidates'):
                    self.assertEqual(r[key],other[key])

    def test_diagnostics(self):
        for row,boot in zip(split()[1:],estimate()[1:]):
            a=self.data[row[0],'all','pair_limit_active']
            b=self.data[row[0],'all','pair_limit_limit']
            self.assertEqual(row[1:4],[int(a['trades']),int(b['trades']),int(b['misses'])])
            self.assertEqual(row[4],float(a['end']))
            self.assertEqual(row[6],float(b['end']))
            self.assertLess(abs(boot[3]-(row[6]-row[4])),.00011)
