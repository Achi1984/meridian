from tempfile import TemporaryDirectory
from pathlib import Path
import unittest
from quality14 import audit

class Quality(unittest.TestCase):
    def test_compare(self):
        with TemporaryDirectory() as temp:
            paths=[Path(temp)/p for p in ['prior','now']]
            def sample(p,day,count):
                p.write_text('Gruppe;Konto;Datenstand UTC;Abschlüsse;Kosten laut Quelle;Funding laut Quelle;Startkapital;Wert;Netto\n01;A;'+day+'T00:00:00Z;'+str(count)+';;;100;102;2\n')
            sample(paths[0],'2026-12-23',3)
            sample(paths[1],'2026-12-24',5)
            a=audit(*paths).iloc[0]
            self.assertEqual(a.new_closes,2)
            self.assertFalse(a.reported_costs)
            self.assertEqual(a.hours_advanced,24)
            self.assertEqual(a.balance_gap,0)
            sample(paths[1],'2027-01-01',6)
            with self.assertRaises(ValueError): audit(*paths)
