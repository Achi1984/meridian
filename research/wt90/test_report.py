import csv
import hashlib
from pathlib import Path
import unittest
from check_tape import check


class Report(unittest.TestCase):
    def test_tape(self):
        self.assertEqual(hashlib.sha256(Path('replay.json').read_bytes()).hexdigest(),
                         'a56e6d259d2188495891a4628984054944423d046cc99c6cf4b292a85c730481')
        check()

    def test_reference(self):
        with open('benchmark.csv') as f:
            found=[(int(r['trades']),int(r['wins']),float(r['full_balance']),float(r['full_stress']))
                   for r in csv.DictReader(f) if r['period']=='check24']
        self.assertEqual(found,[(154,77,188.307,151.7539),(123,60,223.3227,187.9881)])

    def test_coverage(self):
        with open('results.csv') as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),15)
        for r in rows:
            self.assertEqual(int(r['signals']),sum(int(r[k]) for k in ('blocked','missing','trades')))
