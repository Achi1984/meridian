import json
from pathlib import Path
import unittest

from funding import reconcile


class TestFunding(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name('btc.json').read_text())

    def test_paper(self):
        r = reconcile(self.data)
        self.assertAlmostEqual(r['net'],47.71098271316419)
        self.assertAlmostEqual(r['double_fees'],42.50039950652382)
        self.assertEqual(r['repairs'][0]['adjustment'],0)
        self.assertLess(r['double_execution_without5'],0)

    def test_missing_bracket(self):
        self.data['proof']['rates'].pop()
        with self.assertRaises(ValueError):
            reconcile(self.data)

    def test_different_payment(self):
        self.data['proof']['rates'][1][1] *= 2
        with self.assertRaises(ValueError):
            reconcile(self.data)

    def test_due_in_gap(self):
        self.data['trades'][0][-1].insert(0,1795910400000)
        with self.assertRaises(ValueError):
            reconcile(self.data)
