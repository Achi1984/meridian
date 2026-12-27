import json
from pathlib import Path
import tempfile
import unittest
from archive import BOUND, Q, extract, stats, np


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d=Path(d.name)

    def test_strict_order(self):
        for ts in ([Q,Q],[2*Q,Q],[BOUND],[Q+1],[]):
            with self.assertRaises(ValueError):
                stats(ts,Q)
        self.assertEqual(stats([Q,3*Q],Q)['gaps'],1)

    def test_csv_cut(self):
        p=self.d/'in.csv'
        p.write_text('day,price\n2026-11-30,1\n2026-12-01,2\n')
        q=self.d/'out.csv'
        self.assertEqual(extract(p,q)['rows'],1)
        self.assertNotIn('12-01',q.read_text())
        self.assertIn('12-01',p.read_text())

    def test_funding_cut(self):
        p=self.d/'in.json'
        p.write_text(json.dumps(dict(bars=[dict(time=BOUND-Q),dict(time=BOUND)],
                                     rates={BOUND-Q:.1,BOUND:.2})))
        q=self.d/'out.json'
        extract(p,q)
        d=json.loads(q.read_text())
        self.assertEqual(d['bars'],[dict(time=BOUND-Q)])
        self.assertEqual(d['rates'],{str(BOUND-Q):.1})

    def test_npz(self):
        p=self.d/'in.npz'
        q=self.d/'out.npz'
        np.savez(p,time=[BOUND-Q,BOUND],price=[1,2])
        extract(p,q)
        with np.load(q) as f:
            self.assertEqual(f['price'].tolist(),[1])
        np.savez(p,time=[BOUND-Q,BOUND],price=[1])
        with self.assertRaises(ValueError):
            extract(p,q)
