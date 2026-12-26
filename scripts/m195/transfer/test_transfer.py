"""Offline checks for M19.46. Run from this directory."""
import unittest
from compute import accepted, clean_bar, FIRST, STEP, MARK
from acquire import SYMS, DATES
from ledger import LOCK, guard

class TransferTest(unittest.TestCase):
    def test_calendar(self):
        self.assertEqual(len(SYMS),4)
        self.assertEqual(DATES[-1],"2026-12-20")
        with self.assertRaises(ValueError):
            guard(LOCK)

    def test_previous_only(self):
        spot=dict(volume=[10,10],buy=[5,9])
        perp=dict(volume=[10,10],buy=[6,1])
        self.assertTrue(accepted(spot,perp,1))
        self.assertFalse(accepted(spot,perp,2))
        with self.assertRaises(ValueError):
            accepted(spot,perp,0)

    def test_filter(self):
        for v1,b1,v2,b2,expected in [(10,4,10,5,False),(10,6,10,6,False),
                                     (0,0,10,6,False),(1,0,0,0,False),(10,5,10,6,True)]:
            self.assertEqual(accepted(dict(volume=[v1],buy=[b1]),dict(volume=[v2],buy=[b2]),1),expected)

    def test_bar(self):
        row=[FIRST,100,110,95,96,10,'1']
        self.assertEqual(clean_bar(row)['close'],96)
        for k,value in [(0,FIRST+1),(0,MARK),(0,FIRST-STEP),(4,'nan'),(3,105),(5,-1),(-1,'0')]:
            invalid=row.copy()
            invalid[k]=value
            with self.assertRaises(ValueError):
                clean_bar(invalid)

if __name__=='__main__':unittest.main()
