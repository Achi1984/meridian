from unittest import TestCase
from review270 import details
from csv import DictReader
import json
from pathlib import Path

class Review(TestCase):
    def test_loss_counts(self):
        rows=details()
        losses=[r for r in rows if r['status']=='sl']
        self.assertEqual(len(losses),9)
        self.assertEqual(sum(r['favorable_pct']>1.5 for r in losses),4)
        self.assertEqual(sum(r['favorable_pct']>2 for r in losses),2)
        self.assertEqual(sum(r['transaction_count'] for r in rows),4444554)

    def test_reconcile(self):
        rows=details()
        for r in rows:
            self.assertAlmostEqual(r['gross']+r['funding_pnl']-r['costs'],r['net'],12)
        self.assertAlmostEqual(150+sum(r['net'] for r in rows),140.197,4)

    def test_features(self):
        with open('context.csv') as f:features=list(DictReader(f))
        for a,b in zip(details(),features,strict=True):
            self.assertEqual(a['entry'],b['entry'])
            self.assertEqual(a['status'],b['status'])
            self.assertGreater(float(b['btc24_pct']),0)
            self.assertLess(float(b['oi_pct']),0)
            self.assertGreater(float(b['pressure_start']),float(b['pressure_next']))

    def test_published_rehearsal(self):
        r=json.loads(Path('rehearsal.json').read_text())
        self.assertIn('gap',r['after']['issues'])
        self.assertLess(r['snapshot']['rows']['heartbeat'],r['source']['beats'])
        self.assertLess(r['source']['beats'],r['recovered']['beats'])
        self.assertFalse(r['recovered']['complete_bars'])
        self.assertGreater(r['recovered']['events'],0)
