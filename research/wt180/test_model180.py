from unittest import TestCase
from run import select,BAR
from report import summary

class Model(TestCase):
    def test_refill(self):
        rows=[dict(t=i*BAR,exit=j*BAR,btc=b,prior=100)
              for i,j,b in [(1,3,100),(2,4,101),(4,5,101),(5,6,102)]]
        self.assertEqual(list(select(rows)),[rows[1],rows[3]])
        self.assertEqual(list(select(rows,False)),[rows[0],rows[2]])

    def test_costs_days(self):
        trades=[dict(t=i*96*BAR,r=r,z=r-.01) for i,r in [(1,.1),(1,.1),(2,-.1),(3,.1),(4,.1)]]
        s=summary('test',trades)
        self.assertEqual(s[3],4)
        self.assertEqual(s[9],135)
        self.assertAlmostEqual(s[8],150*1.08**4*.88,4)
