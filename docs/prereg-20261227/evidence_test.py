import csv, unittest
from evidence import sign, table, issue, Path, Counter
HERE=Path(__file__).parent


class EvidenceTests(unittest.TestCase):
    def test_numeric(self):
        self.assertEqual(sign('-1e-12'),'negative')
        self.assertEqual(sign('-0'),'zero')
        self.assertEqual(sign(''),'unknown')
        with self.assertRaises(ValueError):
            sign('nan')

    def test_corruption(self):
        with self.assertRaisesRegex(ValueError,'table hash'):
            list(table('m14/results.csv',b'changed','0'*64,{},{}))

    def test_plan(self):
        self.assertEqual(issue('m13/registry/repeats.csv',{'issue':'2352'}),2352)
        self.assertEqual(issue('m1594/results.csv',{}),2520)
        with self.assertRaises(KeyError):
            issue('other/results.csv',{})

    def test_coverage(self):
        with (HERE/'evidence.csv').open() as f:
            data=list(csv.DictReader(f))
        self.assertEqual(len(data),1952)
        self.assertEqual(len({r['source'] for r in data}),1952)
        self.assertEqual(sum(bool(r['alias_of']) for r in data),27)
        self.assertEqual(sum(bool(r['exact_copy_of']) for r in data),2)
        self.assertTrue(all(r['approval']=='blocked' for r in data))
        self.assertEqual(Counter(r['sign'] for r in data),dict(negative=645,positive=1296,unknown=11))
        with (HERE/'evidence_sources.csv').open() as f:
            sources=list(csv.DictReader(f))
        self.assertEqual(len({r['issue'] for r in sources}),56)
        self.assertEqual(len({r['path'] for r in sources}),61)
        self.assertEqual(sum(int(r['rows']) for r in sources),1952)
        self.assertEqual(sum(int(r['negative']) for r in sources),645)
