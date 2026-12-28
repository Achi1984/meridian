import os,csv,unittest
from unittest.mock import patch
import review as r
class YearEnd(unittest.TestCase):
    def test_inventory(self):
        rows=list(csv.DictReader((r.O/'sources.csv').read_text().splitlines()))
        r.check_scope(rows)
        for bad in [rows[:-1],rows[:-1]+rows[:1],[dict(rows[0],access='allowed')]+rows[1:]]:
            with self.assertRaises(ValueError):r.check_scope(bad)
    def test_cutoff(self):
        c=1796083200000
        r.boundary(c-3,c-2,c-1)
        for bad in [(c-2,c-1,c),(c-2,c-3,c-1),(1,2,1798761600000),(True,2,3),(1,None,2)]:
            with self.assertRaises(ValueError):r.boundary(*bad)
    def test_denial(self):
        with patch.dict(os.environ,{'ENABLE_2027':'1'}),r.blind.simulation() as day:
            for f in [day.activate,day.evaluate,day.ingest,day.read,day.export]:
                with self.assertRaises(PermissionError):f()
    def test_freeze(self):
        self.assertEqual(r.verify_controls()['blocked'],10)
    def test_stress(self):
        self.assertEqual(r.reconcile()['stress'],0)
