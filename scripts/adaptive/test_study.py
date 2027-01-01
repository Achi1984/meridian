import unittest
from unittest.mock import patch
from study import signals, width, replay, stats


class AdaptiveTest(unittest.TestCase):
    def setUp(self):
        self.b = [[100,100,100,100,1] for _ in range(306)]
        self.r = dict(direction=1,time=1260,funding_time=8460,funding_paid=1)

    def test_grid_delay_and_missing(self):
        # Decision 1560, latest permitted 1260, rounded down to 1200.
        oi = {300:5,1200:6,1500:1}
        self.assertEqual(signals(self.b,oi,1260,5,1),(0,1,0,0))
        del oi[300]
        self.assertIsNone(signals(self.b,oi,1260,5,1))
        self.assertEqual(width(None),75)

    def test_votes_and_causality(self):
        for i in range(70):
            self.b[i] = [100+i]*4+[1+(i>=65)]
        self.b[70:] = [None]*236
        oi = {300:5,1200:6}
        self.assertEqual(signals(self.b,oi,1260,5,1),(1,1,1,1))
        self.assertEqual(signals(self.b,oi,1260,5,-1),(1,1,0,0))
        self.assertEqual([width([1]*n) for n in range(5)],[50,50,75,100,100])

    def test_long_gap_next_bar(self):
        self.b[65] = [100,102,98,101.5,1]
        self.b[66] = [99,101,98,100,1]
        x = replay(self.r,self.b,{},'adaptive')
        self.assertEqual((x['minute'],x['price']),(1,99))
        self.assertAlmostEqual(x['stress'],-13.98)

    def test_short(self):
        self.r['direction'] = -1
        self.b[65] = [100,102,98,98,1]
        self.b[66] = [98,100,98,99,1]
        self.assertAlmostEqual(replay(self.r,self.b,{},'adaptive')['price'],98.735)

    def test_never_loosen(self):
        self.b[69] = [100,102,100,102,1]
        for j in range(70,75):
            self.b[j] = [102]*4+[1]
        self.b[75] = [102,102,101.4,102,1]
        with patch('study.signals',side_effect=[(0,)*4,(1,)*4]):
            x = replay(self.r,self.b,{},'adaptive')
        self.assertAlmostEqual(x['price'],101.49)
        self.assertEqual(x['minute'],10)

    def test_funding_and_fallback(self):
        x = replay(self.r,self.b,{},'adaptive')
        self.assertEqual((x['net'],x['stress'],x['missing']),(-3,-5,47))

    def test_trim_independently(self):
        rows = [dict(direction=1,net=x,stress=-x,updates=0,missing=0)
                for x in [-2,1,7,-4,1,0]]
        st = stats(rows)
        self.assertEqual((st['dd'],st['ex5'],st['double_ex5']),(4,-4,-7))
