import unittest
from capital19 import census,match

class CapitalTest(unittest.TestCase):
    def test_missing_is_unknown(self):
        rows=[['']*10+[x] for x in ('','0','2','1')]
        self.assertEqual(census(rows),dict(rows=4,unknown=1,flat=1,occupied=2,reported_positions=3))

    def test_negative_rejected(self):
        with self.assertRaises(ValueError):
            census([['']*10+['-1']])

    def test_unmatched_timestamp(self):
        with self.assertRaises(ValueError):
            match(1798400535909,['','','2026-12-27T19:42:14Z'])
