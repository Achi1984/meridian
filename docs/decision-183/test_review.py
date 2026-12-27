import csv, unittest
from pathlib import Path
from collections import Counter
import replay
ROOT=Path(__file__).resolve().parent

def read(name):
    path=ROOT/name
    if name.startswith('../') and not path.exists():path=ROOT.parent/'finalblock/unresolved.csv'
    with path.open() as f:
        return list(csv.DictReader(f))

class Review(unittest.TestCase):
    def test_scopes(self):
        r=read('trace.csv')
        self.assertEqual(len(r),38)
        self.assertEqual({x['scope'] for x in r},{x['scope'] for x in read('../prereg-20261227/unresolved.csv')})
        self.assertEqual({x['scope'] for x in r if x['attribution']=='unresolved'},{'MA03','MA05'})
        self.assertTrue(all(x['usage']=='document_only' for x in r))

    def test_counts(self):
        r=read('definitions.csv')
        self.assertEqual(len(r),178)
        self.assertEqual(len({x['definition'] for x in r}),178)
        self.assertEqual(len({x['file'] for x in r}),15)
        self.assertEqual(Counter(x['definition'][:3] for x in r),dict(M13=87,M14=14,M15=11,M17=10,M19=17,M22=9,M23=30))

    def test_results(self):
        scores=replay.verified((ROOT/'scores195.csv').read_bytes(),'scores195.csv').decode()
        output=replay.verified((ROOT/'replay.txt').read_bytes(),'result').decode()
        replay.compare(output,scores)
        for bad in [output.replace('34 147','34 148'),output.replace('1420.49','1420.59'),output.split('OKX 14')[0]]:
            with self.assertRaises(ValueError):replay.compare(bad,scores)

    def test_wrong_input(self):
        with self.assertRaises(ValueError):replay.verified(b'','archive')
