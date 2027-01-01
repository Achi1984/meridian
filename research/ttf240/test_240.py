import unittest
from run240 import *


def row(k,p,s=None,tags=()):
    return dict(id=k,cmcRank=k,symbol=s or 'S'+str(k),tags=tags,quote={'USD':{'price':p}})


class Rules(unittest.TestCase):
    def test_acceleration(self):
        value,prev = score([100,90,99],[100,100,100])
        self.assertAlmostEqual(value,.2)
        self.assertAlmostEqual(prev,-.1)

    def test_no_down_winners(self):
        self.assertIsNone(score([100,70,69],[100,100,80]))
        self.assertIsNone(score([100,100,110],[100,100,110]))
        self.assertIsNone(score([100,120,126],[100,100,100]))

    def test_bad_values(self):
        for a in ([1,1],[0,2,4],[1,1,math.inf]):
            with self.assertRaises(ValueError):
                score(a,[1,1,1])

    def test_identity(self):
        a,b,c = [[row(1,10),row(2,p)] for p in (12,9,10)]
        self.assertEqual(choose([a,b,c])[1][2],'S2')
        self.assertEqual(choose([a,b,c],True),(0,None))
        b[1]['symbol'] = 'Z'
        self.assertEqual(choose([a,b,c]),(0,None))

    def test_duplicate(self):
        a,b,c = [[row(1,10),row(2,p)] for p in (12,9,10)]
        b.append(row(3,10,'S2'))
        self.assertEqual(choose([a,b,c]),(0,None))

    def test_age(self):
        self.assertEqual(scale('age',4,0),1)
        self.assertEqual(scale('age',5,0),.5)
        self.assertEqual(scale('start',1,0),.5)
        self.assertEqual(scale('start',2,0),1)

    def test_pullback(self):
        self.assertTrue(pullback(10,[12]*6+[11],1.05))
        self.assertFalse(pullback(10,[12]*7,1.05))
        self.assertFalse(pullback(10,[12]*6+[11],1.1))
        with self.assertRaises(ValueError):
            pullback(10,[12],1.05)

    def test_win(self):
        self.assertTrue(win(10,11,100,109))
        self.assertFalse(win(10,11,100,110))
        self.assertFalse(win(10,9,100,80))
