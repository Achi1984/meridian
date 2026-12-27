from guard65 import Ledger,simulate,plan,CAP
from unittest import TestCase
from stress65 import compare

class Checks(TestCase):
    def setUp(self):
        self.l=Ledger(10014000)
        self.l.reserve(1,10,10000,14)
    def test_exact(self):
        self.assertEqual(self.l.available,0)
    def test_short(self):
        self.assertEqual(plan(10013999,10,10000,14).lots,9)
    def test_fee_rounding(self):
        self.assertEqual(plan(101,1,1,1).reserve_per_lot,101)
    def test_missing_book(self):
        self.assertRaises(ValueError,simulate,CAP,1,2,7,7,None)
    def test_empty(self):
        self.assertEqual(simulate(CAP,1,2,7,7,[]).status,'EMPTY')
    def test_jump(self):
        self.assertEqual(simulate(CAP,1,2,7,7,[(3,10)]).filled,0)
    def test_partial(self):
        r=simulate(CAP,8,2,7,7,[(1,1),(2,2),(3,99)])
        self.assertEqual((r.status,r.filled,r.held),('PARTIAL',3,0))
    def test_invalid(self):
        for v in [True,None,-1,0,1.0,float('nan')]:
            self.assertRaises(ValueError,plan,CAP,v,12,7)
        self.assertRaises(ValueError,plan,CAP+1,1,12,7)
    def test_bad_depth(self):
        for b in [[(3,1),(1,1)],[(1,1),(1,3)],[(3,0)],[(1,2),None]]:
            self.assertRaises(ValueError,simulate,CAP,1,2,7,7,b)
    def test_no_double_reservation(self):
        self.assertEqual(self.l.reserve(2,1,10000,14).lots,0)
        self.assertRaises(ValueError,self.l.reserve,1,1,1,1)
    def test_conflict(self):
        self.l.fill(1,1,10000,1,14)
        self.assertRaises(ValueError,self.l.fill,1,1,9999,1,14)
        self.assertRaises(ValueError,self.l.reserve,2,1,1,1)
    def test_duplicate_after_close(self):
        self.l.fill(1,1,10000,1,14)
        self.l.finish(1,1,1,1000000,1400,terminal=True)
        self.l.fill(1,1,10000,1,14)
        self.l.finish(1,1,1,1000000,1400,terminal=True)
        self.assertEqual(self.l.available,9012600)
    def test_timeout(self):
        self.l.fill(1,1,10000,1,14)
        self.assertEqual(self.l.records[1].held,9012600)
        self.assertEqual(self.l.available,0)
    def test_overfill(self):
        self.assertRaises(ValueError,self.l.fill,1,1,9999,11,7)
        self.assertEqual(self.l.available,0)
    def test_gapped(self):
        self.assertRaises(ValueError,self.l.fill,1,2,9999,1,7)
        self.assertTrue(self.l.blocked)
    def test_fee_shock(self):
        self.assertRaises(ValueError,self.l.fill,1,1,9999,1,15)
        self.assertTrue(self.l.blocked)
    def test_price_shock(self):
        self.assertRaises(ValueError,self.l.fill,1,1,10001,1,7)
        self.assertTrue(self.l.blocked)
    def test_missing_terminal_fill(self):
        self.assertRaises(ValueError,self.l.finish,1,1,1,1000000,1400,terminal=True)
        self.assertEqual(self.l.available,0)
    def test_late_fill(self):
        self.l.finish(1,0,0,0,0,terminal=True)
        self.assertRaises(ValueError,self.l.fill,1,1,10000,1,14)
        self.assertTrue(self.l.blocked)
    def test_split(self):
        a=compare((CAP,100,10000,14,7,[(9999,10),(10000,100)]))
        self.assertEqual((a['filled'],a['fees']),(100,70000))
    def test_interim_zero(self):
        self.l.finish(1,0,0,0,0,terminal=False)
        self.assertEqual(self.l.available,0)
        self.assertEqual(self.l.records[1].status,'PENDING')
    def test_interim_partial(self):
        self.l.fill(1,1,10000,1,14)
        self.l.finish(1,1,1,1000000,1400,terminal=False)
        self.assertEqual(self.l.available,0)
        self.l.fill(1,2,10000,1,14)
        self.l.finish(1,2,2,2000000,2800,terminal=True)
        self.assertEqual(self.l.available,8011200)
    def test_invalid_terminal_flag(self):
        self.assertRaises(ValueError,self.l.finish,1,0,0,0,0,terminal=1)
        self.assertEqual(self.l.available,0)
    def test_duplicate_during_partial(self):
        self.l.fill(1,1,9999,3,7)
        old=self.l.available
        self.l.fill(1,1,9999,3,7)
        self.assertEqual(self.l.available,old)
        self.assertEqual(self.l.records[1].filled,3)
