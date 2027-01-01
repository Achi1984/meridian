import csv,hashlib,json,unittest
from pathlib import Path
from report150 import select,metrics


class Audit(unittest.TestCase):
    def test_book(self):
        raw=Path('quotes.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),'d51dcba695c2241459c9197d5befe123421885ad4f932d1ca0e790124e41216e')
        tape={r['j']:r for r in json.loads(Path('ledger.json').read_text()) if r['s']=='ALGO'}
        quotes=json.loads(raw)
        self.assertEqual(set(tape),{r[0] for r in quotes})
        for j,hit,age,bid,ask,allowed in quotes:
            r=tape[j]
            self.assertEqual(hit,r['hit'] is not None)
            if allowed is not None:
                self.assertTrue(0<=age<=1000000)
                self.assertEqual(allowed,r['limit']<ask if r['d']==1 else r['limit']>bid)
            if hit:
                self.assertTrue(allowed)

    def test_coverage(self):
        with open('extra.csv') as f:
            extra=list(csv.DictReader(f))
        with open('ticker.csv') as f:
            alt=list(csv.DictReader(f))
        self.assertEqual(len(extra),26)
        self.assertEqual(len(alt),22)
        self.assertEqual(sum(int(r['bursts']) for r in extra),410)
        self.assertEqual(sum(int(r['covered']) for r in alt)+sum(int(r['eligible']) for r in extra),402)

    def test_paired(self):
        a=[r for r in json.loads(Path('ledger.json').read_text()) if r['s']=='ALGO']
        pair,missing=select(a,['active','tape'])
        self.assertEqual((len(pair),missing),(71,0))
        self.assertEqual(metrics(pair,'tape')[1:5],[51,20,9,153.93])
        self.assertEqual(metrics(pair,'active')[4],160.7973)
