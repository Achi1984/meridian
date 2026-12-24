import unittest
from study35 import select,breakdown


class AttributionTest(unittest.TestCase):
    def test_orders(self):
        x={'X':{'conflict':True},'Y':{'conflict':False}}
        self.assertEqual(select('base',x,{'X','Z'}),{'X':True,'Y':True})
        self.assertEqual(select('veto',x,{'X','Z'}),{'Y':True})
        self.assertEqual(select('half',x,{'X','Z'}),{'X':False,'Y':True})
        self.assertEqual(select('mixed',x,{'X','Z'}),{'Y':True,'Z':False})

    def test_exact_credit(self):
        out=breakdown({'X':-20,'Y':4},{'Y':3,'Z':-2})
        self.assertEqual(out['delta'],17)
        self.assertEqual(out['removed'],20)
        self.assertEqual(out['resized'],-1)
        self.assertEqual(out['added'],-2)

    def test_reject(self):
        with self.assertRaises(ValueError):
            select('unknown',{},set())
