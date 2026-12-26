import unittest
from pairs120 import leg,rank


class Pair(unittest.TestCase):
    def test_signed_carry_and_cost(self):
        bars = [dict(open=100,volume=1,time=-1),dict(open=101,volume=1,time=0)]
        a = leg(bars,{0:.01},0,1,1,7)
        b = leg(bars,{0:.01},0,1,-1,7)
        self.assertAlmostEqual(a+b,-.002814)
        self.assertAlmostEqual(b,(.01-.1407)/100)

    def test_previous_day(self):
        panels = {k:[dict(open=1,close=1) for _ in range(98)] for k in 'ABC'}
        panels['B'][95]['close']=.9
        panels['C'][95]['close']=1.1
        panels['A'][96]['close']=.01
        self.assertEqual(rank(panels,96),('B','C'))
        with self.assertRaises(ValueError):
            rank(panels,97)
