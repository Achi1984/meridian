import unittest
from run55 import Book,combine,size,end,leave


class ExitTest(unittest.TestCase):
    def test_age(self):
        for age in range(16,65):
            for price in (95,100,101,110):
                for trail in (True,False):
                    self.assertEqual(leave(age,100,price,99,110,trail),
                        age==64 or age in (16,32) and price<=100
                        or trail and age>=32 and price<=107.8)

    def test_path(self):
        bars=[(100+i,100+i,100+i,100+i,1) for i in range(66)]
        self.assertEqual(end(bars,0,1,'extend'),64)
        self.assertEqual(end(bars[:47],0,1,'extend'),46)
        self.assertEqual(end(bars,0,1,'pause'),32)
        bars[32]=(132,132,110,110,1)
        self.assertEqual(end(bars,0,1,'trail'),33)

    def test_risk(self):
        self.assertEqual(combine({},{"A":-1},{"A":{}}),{})
        self.assertEqual(combine({'A','B'},{'A','C'}),{'B':1,'C':-1})
        self.assertEqual(size([0]*96),1000)
        self.assertAlmostEqual(size([.05]+[0]*95),500)

    def test_short_funding(self):
        a=Book('short',7)
        for i in range(97,114):
            a.step(1672531200000,i,{'C':[(10,10,10,10,1)]*140},
                   {'C':{100:.001}}, {'C':-1} if i==97 else {})
        self.assertAlmostEqual(a.cash,3999.6)
        self.assertEqual(len(a.closed),1)
