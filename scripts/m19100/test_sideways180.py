"""Independent synthetic checks for sideways decisions."""
import unittest
from history import LOCK
from sideways180 import select,decision,BEGIN,DAY,STEP

PRIOR = [9,11]*10  # population mean 10 and standard deviation 1


class Sideways(unittest.TestCase):
    def test_strict_and_population(self):
        for close,expected in [(8,None),(7.99,'A'),(12.1,None)]:
            self.assertEqual(select({'A':PRIOR+[close]},21),expected)
        self.assertIsNone(select({'A':[10]*20+[1]},21))

    def test_z_rank_then_alphabet(self):
        self.assertEqual(select({'B':PRIOR+[7],'A':[x*10 for x in PRIOR]+[70]},21),'A')
        self.assertEqual(select({'B':PRIOR+[6],'A':[x*10 for x in PRIOR]+[70]},21),'B')

    def test_closed_days_and_phase(self):
        closes = {'A':[5]*7+PRIOR+[7,float('nan')]}
        for label in ('bear','bull','sideways'):
            self.assertEqual(decision(closes,BEGIN,{BEGIN:label}),
                             'A' if label=='sideways' else None)
        with self.assertRaises(ValueError):
            decision(closes,BEGIN,{})

    def test_reject(self):
        for ts in (BEGIN+STEP,LOCK-DAY-STEP,LOCK):
            with self.assertRaises(ValueError):
                decision({},ts,{ts:'sideways'})
        for row in (PRIOR, PRIOR+[0], PRIOR+[True], PRIOR+[float('nan')]):
            with self.assertRaises(ValueError):
                select({'A':row},21)
