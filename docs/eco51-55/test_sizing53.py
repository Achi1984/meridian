from unittest import TestCase
from sizing53 import D,audit
from costs54 import allocate

class Sizes(TestCase):
    def test_fee(self):
        r=audit(100,1,D('.2'),500,D(100),D('.08'))
        self.assertFalse(r['above'])
        self.assertTrue(r['with_fee_above'])
        self.assertIsNone(r['actual'])
    def test_lot(self):
        with self.assertRaises(ValueError):audit(100,10,D('.1'),101,100,0)
    def test_budget(self):
        for v in [0,-5]:
            with self.assertRaises(ValueError):audit(v,1,D('.2'),500,100,0)
    def test_excess(self):
        self.assertEqual(audit(100,1,D('.2'),500,D('101.3'),D('.08'))['excess'],D('1.3'))
    def test_unallocated(self):
        self.assertIsNone(allocate([])['confirmed_cents'])
