import unittest
from history import LOCK
from short195 import pick,prior,trade,STEP,DAY


class BearShort(unittest.TestCase):
    def test_strict(self):
        self.assertIsNone(pick({'ETH':(2.,[3.]*19+[2.])}))
        self.assertEqual(pick({'ETH':(1.5,[2.]*20),'SOL':(8.,[10.]*20)}),'ETH')

    def test_decimal_tie(self):
        self.assertEqual(pick({'SOL':(.9,[1.]*20),'ADA':(.09,[.1]*20)}),'ADA')

    def test_lookback_excludes_signal_day(self):
        self.assertEqual(prior([1]+[2]*20+[.1,0],[1]*21+[1.9,100],22),(1.9,[2]*20))

    def test_carry(self):
        t=1640995200000
        prices={t:90,t+STEP:100,t+32*STEP:105,t+DAY:95,t+DAY+STEP:80}
        rates={t:.5,t+32*STEP:.01,t+DAY:-.001}
        a,b,r7,r14,s=trade('SOL',t,prices,rates)
        self.assertEqual((a,b,s),(t+STEP,t+STEP+DAY,'SOL'))
        self.assertAlmostEqual(r7,(20+1.05-.095-180*.0007)/100)
        self.assertAlmostEqual(r14,(20+1.05-.095-180*.0014)/100)

    def test_invalid_and_lock(self):
        with self.assertRaises(ValueError):
            pick({'SOL':(5.,[5.]*19)})
        with self.assertRaises(ValueError):
            pick({'SOL':(5.,[float('nan')]*20)})
        with self.assertRaises(ValueError):
            trade('SOL',LOCK,{}, {})
