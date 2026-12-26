import unittest
from history import LOCK
from mimic185 import FIRST, DAY, predict, score


class Mimic(unittest.TestCase):
    def test_strict_cut_and_previous_days(self):
        rows = [(10,9)]*40+[(90,10)]
        self.assertIsNone(predict({'A':rows},FIRST,20))
        rows[-1]=(90,11)
        self.assertEqual(predict({'B':rows,'A':rows+[(500,200)]},FIRST,20),'A')
        rows[10]=(15,9)
        self.assertIsNone(predict({'A':rows},FIRST,40))
        self.assertEqual(predict({'A':rows},FIRST,20),'A')

    def test_symbol_mismatch(self):
        r=score({(1,'A'),(2,'B')},{(1,'C'),(2,'B')})
        self.assertEqual((r['tp'],r['fp'],r['fn'],r['wrong_symbol'],r['f1']),(1,1,1,1,.5))
        self.assertIsNone(score(set(),set())['f1'])

    def test_lock(self):
        for t in [FIRST-DAY,LOCK,LOCK+DAY]:
            with self.assertRaises(ValueError):
                predict({},t,20)
