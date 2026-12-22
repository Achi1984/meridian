import unittest
from panels import sunday,monday,oi
from datetime import date


class CalendarTests(unittest.TestCase):
    def test_expiry(self):
        rows={'10000':[8200,100],'30000':[30000,110]}
        self.assertAlmostEqual(oi(rows,10000,30000),.1)
        for t in (8199,10001):
            rows['10000'][0]=t
            self.assertIsNone(oi(rows,10000,30000))
        self.assertIsNone(oi({},10000,30000))

    def test_no_gap_profit(self):
        opening=200000
        marks={'0':[1,2],str(opening):[3,4],str(opening+3600):[5,6],
               str(opening+14400):[7,8]}
        self.assertEqual(sunday(marks,3600,opening-900),(2,3,5,8))

    def test_monday(self):
        f={'2025-01-03':[10,11],'2025-01-06':[12,13]}
        e={'2025-01-06':[20,21]}
        self.assertEqual(monday(f,e,date(2025,1,5)),(11,12,20,21))
        with self.assertRaises(KeyError):
            monday(f,{},date(2025,1,5))
