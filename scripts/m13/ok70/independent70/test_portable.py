"""Standard-library equivalents for running Claude's boundary cases offline."""
import unittest
from independent70.reference import size

class Reference(unittest.TestCase):
    def test_boundaries(self):
        v=[1000]*60
        for vol,expected in [(v,10),(v[:-1]+[600],6),([200]*30+[1000]*30,6),([499]*60,0)]:
            self.assertEqual(size(100,vol,0,'liquid'),expected)
        for bad in [None,float('nan'),float('inf'),-1,'x']:
            for mode in ('liquid','both'):
                self.assertEqual(size(100,v[:-1]+[bad],0,mode),0)
        self.assertEqual(size(5,None,0,'weekly'),5)
        self.assertEqual(size(4.99,None,0,'weekly'),0)
        self.assertEqual(size(1000,[1e6]*60,2,'both'),250)
