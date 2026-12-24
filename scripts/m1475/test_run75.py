import unittest
from run75 import decide,keep,Replay


class FilterTest(unittest.TestCase):
    def test_limit(self):
        self.assertEqual(decide(100,90,100,.001),(True,True,-.1))
        self.assertEqual(decide(100,91,100,.001)[:2],(True,False))
        self.assertEqual(decide(100,90,100,0)[:2],(False,False))

    def test_missing(self):
        for v in (0,-1,None,float('nan')):
            self.assertEqual(decide(100,90,v,.001),(True,False,None))
            self.assertEqual(decide(v,90,100,.001),(False,False,None))

    def test_phase(self):
        row=dict(blocked=True,relative=False,up=False)
        self.assertFalse(keep('down',row))
        self.assertTrue(keep('up',row))
        self.assertTrue(keep('half',row))
        self.assertTrue(keep('relative',row))

    def test_half(self):
        a=Replay('scaled_long',7)
        b={'C':[(10,10,10,10,1)]*120}
        for i in range(97,114):
            a.step(1672531200000,i,b,{'C':{100:.001}}, {'C':False} if i==97 else {})
        self.assertEqual(a.notional,500)
        self.assertAlmostEqual(a.cash,3998.8)
