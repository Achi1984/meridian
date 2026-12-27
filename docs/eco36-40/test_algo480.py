"""Private segment regression only. Never fetch data or issue orders."""
import unittest
from pathlib import Path
from decimal import Decimal as D
from unittest.mock import patch
from tempfile import TemporaryDirectory

@unittest.skipUnless((Path(__file__).resolve().parents[1]/'l240/manifest.json').exists(),'private inputs required')
class Coverage(unittest.TestCase):
    def test_loss_not_imputed(self):
        import algo480 as a
        out=a.run()
        self.assertEqual((out['n'],out['covered']),(2,5))
        self.assertIsNone(out['pairs'][-1]['proxy'])
        self.assertIsNone(out['legs'][-1]['vwap'])
        self.assertLess(out['model_all'],out['model'])
        self.assertEqual(out['model_all']-out['model'],out['pairs'][-1]['model'])
        self.assertEqual(out['state'],'BLOCKED')
        for side in out['legs'][:-1]:
            self.assertEqual(side['fee'],side['value']*D('0.0007'))
            self.assertGreater(side['age_ms'],0)
    def test_tampering(self):
        import algo480 as a
        with TemporaryDirectory() as d,patch.object(a,'DEST',Path(d)):
            (Path(d)/'manifest.json').write_text('{}')
            with self.assertRaises(ValueError):a.run()
