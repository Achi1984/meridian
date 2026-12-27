import unittest
from review import stress

class StressTest(unittest.TestCase):
    def test_credit(self):
        self.assertEqual(stress(10,2,1,1,2000)['stress'],7)
    def test_debit(self):
        self.assertEqual(stress(10,2,1,-1,2000)['stress_additional_bp'],30)
    def test_deficit(self):
        self.assertEqual(stress(-1,2,0,0,100)['additional_bp'],0)
    def test_no_promotion(self):
        row=stress(100,0,0,0,2000)
        self.assertIsNone(row['executable_net'])
        self.assertEqual(row['decision'],'BLOCKED')
    def test_invalid(self):
        for v in (0,-1,float('nan')):
            with self.assertRaises(ValueError):
                stress(10,1,1,0,v)
