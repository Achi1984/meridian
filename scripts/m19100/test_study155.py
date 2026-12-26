import unittest
from study155 import replay,decision
from history import LOCK


class Combined(unittest.TestCase):
    def test_strict_phase(self):
        for phase,expected in [('bear',(60,1)),('bull',(120,.5)),('sideways',(None,0))]:
            self.assertEqual(decision(phase,60,False,True,153),expected)
        self.assertEqual(decision('bear',60,True,True,153),(None,0))
        self.assertEqual(decision('bear',None,False,True,153),(None,0))

    def test_switch_and_lots(self):
        rows=[(10,100,.1,.1,10,True),(50,110,.1,.1,10,True)]
        trades,orders=replay(rows,[],{10:(50,-.1,1)},14,'adaptive','ALGO')
        self.assertEqual(trades,[(50,-90.),(110,90.)])
        trades,orders=replay(rows,[],{10:(50,-.1,.5)},14,'adaptive','ALGO')
        self.assertEqual(trades,[(50,-40.),(100,50.)])
        self.assertEqual(len(orders),1)

    def test_fractional(self):
        trades,_=replay([(10,100,.1,.1,2000,True)],[],{10:(50,-.1,.5)},14,'adaptive','ETH')
        self.assertEqual(len(trades),2)
        self.assertAlmostEqual(sum(x[1] for x in trades),0)

    def test_lock(self):
        with self.assertRaises(ValueError):
            replay([(10,LOCK,.1,.1,10,True)],[],{},14,'adaptive','ETH')
