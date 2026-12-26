import unittest
from itertools import product
from study185 import alloc,route,LABELS,DAY,gates


class TestRotation(unittest.TestCase):
    def test_constant_core(self):
        for s,f,r in product(LABELS,LABELS,(183,184)):
            a,l,w,c=alloc(s,f,r)
            self.assertEqual(a,.5)
            self.assertEqual(a+l+w+c,1.)
            self.assertEqual(c,.5 if s=='bear' or (r==184 and s!=f) else 0)
            self.assertFalse(l*w)

    def test_route(self):
        d=DAY
        streams={k:[(t+1,t+d+1,0.,0.,k) for t in (d,2*d,3*d)] for k in ('long','sideways')}
        slow={d:'bull',2*d:'sideways',3*d:'bear'}
        fast=dict.fromkeys(slow,'sideways')
        self.assertEqual([r[-1] for r in route(streams,slow,fast,183)],['long','sideways'])
        self.assertEqual([r[-1] for r in route(streams,slow,fast,184)],['sideways'])

    def test_fail_closed(self):
        with self.assertRaises(ValueError):
            alloc('bull','unknown',184)
        with self.assertRaises(ValueError):
            list(gates([]))
