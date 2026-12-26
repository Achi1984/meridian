import unittest
from exits140 import M, plan, fill, replay


class ExitTest(unittest.TestCase):
    def test_decision(self):
        bars=[dict(open=1,close=1)]*120
        self.assertIsNone(plan('half',0,bars,{(0,120):True},{}))
        bars[119]=dict(close=2)
        self.assertEqual(plan('half',0,bars,{(0,120):True},{}),120)
        self.assertEqual(plan('protect',0,bars,{},{(0,60):None,(0,120):True}),120)
        self.assertIsNone(plan(60,0,[],{(0,60):True},{}))
        self.assertEqual(plan(60,0,[],{(0,60):False},{}),60)

    def test_latency(self):
        bars=[dict(volume=0)]*22
        bars[17]=bars[21]=dict(volume=1)
        self.assertEqual(fill(0,15,bars,set()),17)
        self.assertEqual(fill(0,15,bars,{15*M}),21)
        with self.assertRaises(ValueError):
            fill(0,15,[dict(volume=0)]*22,set())

    def test_partial_and_release(self):
        rows=[(10,100,.1,.1,10,True),(50,110,.1,.1,10,True)]
        for rule in (15,'half'):
            trades,orders=replay(rows,[],{(10,rule,7):(50,-.1)},7,'adaptive',rule)
            if rule=='half':
                self.assertEqual(trades,[(50,-40.),(100,50.)])
                self.assertEqual(len(orders),1)
            else:
                self.assertEqual(trades,[(50,-90.),(110,90.)])
                self.assertEqual(len(orders),2)
