import unittest
from lf50 import select,delayed,ret
from source50 import peak


class LFTests(unittest.TestCase):
    def test_seconds(self):
        self.assertEqual(peak([1,1,2,60]),3)
        self.assertEqual(peak([1,1,2,61]),2)

    def test_reaction(self):
        self.assertTrue(delayed(1,100,101,100,100))
        self.assertTrue(delayed(-1,100,98,100,99))
        self.assertFalse(delayed(-1,100,98,100,98))
        self.assertFalse(delayed(-1,100,101,100,99))
        with self.assertRaises(ValueError):
            delayed(-1,100,99,0,100)

    def test_direction(self):
        quotes=[[100,98,100,101]]+[[100,99,100,101]]*19
        row=[0,[[9,8,2],[4,3,7]],100,99,quotes]
        x=select(row)
        self.assertEqual((x['cluster'],x['fall'],x['side'],x['n']),(1,1,-1,19))
        self.assertAlmostEqual(x['lag11'],-122.11)
        self.assertAlmostEqual(x['lagrev11'],77.89)
        row[3]=None
        self.assertEqual(select(row),'missing_oi')

    def test_both_legs(self):
        self.assertAlmostEqual(ret([2,4,10,10],-1,22),-44)
