import unittest
from study import add,features

class DataChecks(unittest.TestCase):
    def test_alignment(self):
        items=list(features())
        self.assertEqual(len(items),171)
        self.assertEqual(len(set(t for _,t in items)),171)
        self.assertEqual({t%86400 for _,t in items},{22*3600,23*3600})

    def test_bad_minutes(self):
        series={}
        add(series,0,5000,5000.25)
        for t,p in [(0,5000),(60,0),(120,1.1),(181,5000),(240,float('nan'))]:
            with self.assertRaises(ValueError):
                add(series,t,p,p)
