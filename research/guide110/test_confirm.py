import unittest
from confirm import flags,delayed,data
from early110 import paired


class Entry(unittest.TestCase):
    def test_strict(self):
        self.assertEqual(flags(-1,95,100,10,5,5),(True,True))
        self.assertEqual(flags(1,104,100,10,4,5),(False,False))

    def test_funding(self):
        t=dict(side=1,start=0,end=14400,entry=100,exit=102,stop=95,funding=-1)
        f=dict(first=100,level=99,next=101,rate=.01)
        self.assertAlmostEqual(delayed(t,f,8),(1-.0008*203)/5.16)
        self.assertIsNone(delayed(t,dict(f,first=99),8))
        self.assertIsNone(delayed(dict(t,end=0),f,8))

    def test_ledger(self):
        rows=paired()
        self.assertEqual(sum(r['changed'] and r['fast'] for r in rows),327)
        self.assertEqual(sum(t['state']==-1 for t in rows),797)
        self.assertEqual(sum(t['wait'] is not None for t in rows),1440)
