import unittest
from itertools import product
from study150 import sell, variants


class TestFirst(unittest.TestCase):
    def test_decisions(self):
        for a,b,c in product((False,True),repeat=3):
            f=(a,b,c)
            self.assertEqual(sell('146',f),not a)
            self.assertEqual(sell('147',f),b)
            self.assertEqual(sell('148',f),not a and not c)

    def test_no_second_attempt(self):
        changes={(1,'protect',bp):(61,.02) for bp in (7,14)}
        flags={60:(True,False,False),120:(False,True,False)}
        cases=variants(changes,{1:60},flags)
        for k in ('146','147','148'):
            self.assertEqual(cases[k][1],{})
        self.assertEqual(cases['protect'][1],changes)

    def test_missing_event(self):
        with self.assertRaises(ValueError):
            variants({(1,'protect',14):(61,.02)},{},{})
