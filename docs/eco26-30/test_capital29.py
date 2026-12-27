from unittest import TestCase
from decimal import Decimal as D
from capital29 import exposure,account

class Coverage(TestCase):
    def test_adjacent(self):
        self.assertEqual(exposure({'x':[(1,4,50)],'y':[(4,9,80)]}),(80,4,0))
    def test_overlap(self):
        self.assertEqual(exposure({'x':[(1,4,50)],'y':[(2,9,80)]}),(130,2,2))
    def test_double_booked(self):
        with self.assertRaises(ValueError):
            exposure({'x':[(1,3,5),(2,6,9)]})
    def test_funding_and_fee(self):
        a,_=account(100,[(1,2,D(100),D(111),D(1),D(2),D(-3),D(12))])
        self.assertEqual(a['min_cash_after_entry_and_fee'],-1)
        self.assertEqual(a['stress_net'],10)
        self.assertIsNone(a['executable_net'])
    def test_stress_debit(self):
        a,_=account(100,[(1,2,D(100),D(106),D(1),D(2),D(3),D(1))])
        self.assertEqual(a['stress_net'],-4)
        self.assertEqual(a['stress_extra_bp'],0)
