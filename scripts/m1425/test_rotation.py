from datetime import date
import unittest
from rotation import dominance,result


class RotationTest(unittest.TestCase):
    def test_sunday_lag(self):
        sample={date(2025,1,5):60,date(2025,1,12):59,date(2025,1,19):62}
        self.assertEqual(dominance(date(2025,1,20),sample),(59,-1))
        self.assertEqual(dominance(date(2025,1,21),sample),(62,3))
        self.assertEqual(dominance(date(2025,1,7),sample),(None,None))

    def test_funding_and_cost(self):
        bars=[(100,),(110,)]
        rates={0:.1,1:.001}
        a=result(bars,rates,0,1,1,7)
        b=result(bars,rates,0,1,-1,7)
        self.assertAlmostEqual(a,100-1.1-1.47)
        self.assertAlmostEqual(a+b,-2.94)
