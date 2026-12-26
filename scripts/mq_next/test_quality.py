from unittest import TestCase
from quality import duration, pairs, STOP, load

class Check(TestCase):
    def test_duplicates(self):
        self.assertEqual(duration([(1,7),(2,8)],[(2,5),(3,9)]),6)
    def test_touch(self):
        self.assertEqual(duration([(1,2)],[(2,3)]),0)
    def test_invalid(self):
        for a,b in [(2,1),(3,3),(0,STOP)]:
            with self.assertRaises(ValueError):
                duration([(a,b)],[])
    def test_direction(self):
        x=list(pairs({1:[('A',1,5,11)],2:[('A',-1,6,9)]}))[0]
        self.assertEqual(x[-4:],[3,0,3,0])
    def test_counts(self):
        records=list(pairs(load()))
        self.assertEqual(len(records),1326)
        self.assertEqual(sum(r[-1] for r in records),14)
