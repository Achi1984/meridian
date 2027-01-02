import unittest
from stability320 import concentration
class Clusters(unittest.TestCase):
    def test_equal(self):
        self.assertEqual(concentration(['a','b','a','b']),(2,.5,2))
    def test_single(self):
        self.assertEqual(concentration(['x']*9),(1,1,1))
    def test_empty(self):
        self.assertEqual(concentration([]),(0,0,0))
