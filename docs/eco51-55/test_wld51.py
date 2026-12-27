from tempfile import TemporaryDirectory
from pathlib import Path
import unittest
from wld51 import classify, pinned


class EntryClockTests(unittest.TestCase):
    def test_interval_without_assumed_execution(self):
        r=classify(10,22,32,55)
        self.assertEqual((r['observed_after_open_ms'],r['observed_to_stop_ms'],
                          r['stop_before_receipt_ms']),(12,10,23))
        self.assertFalse(r['causal_open'])
        self.assertFalse(r['paper_booked_by_hit'])
        self.assertIsNone(r['confirmed_fill'])

    def test_reject_ambiguous_clock(self):
        for row in ((10,10,32,55),(10,32,32,55),(10,22,55,55),
                    (20,10,32,55),(10,40,32,55),(10,22,60,55)):
            with self.subTest(row=row), self.assertRaises(ValueError):
                classify(*row)

    def test_damaged_journal(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'state'
            p.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                pinned(p,'0'*64)
