import unittest
from shock import minutes,pd

class Check(unittest.TestCase):
    def test_threshold(self):
        self.assertEqual(minutes([100,99.1,99,98,97,96,95,94]),30)
        self.assertEqual(minutes([100]*7+[98]),105)
        self.assertEqual(minutes([100]*8),120)
        with self.assertRaises(ValueError):
            minutes([100]*7)
        with self.assertRaises(ValueError):
            minutes([float('nan')]*8)

    def test_inputs(self):
        a=pd.read_csv('events.csv')
        self.assertEqual(len(a),767)
        self.assertFalse(a.duplicated(['symbol','start']).any())
        g=a[a.minutes==120]
        self.assertTrue(g.early.eq(g.end).all())
        self.assertTrue(g.paid.eq(g.full_paid).all())
