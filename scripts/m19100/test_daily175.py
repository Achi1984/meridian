"""Synthetic timing and sign checks for M19.175 daily streams."""
import unittest
from history import LOCK
from daily175 import select, prior, trade, START, BEGIN, END, DAY, STEP


class Daily(unittest.TestCase):
    def test_strict_boundaries(self):
        for row in ((10,11,10,10,10),(10,10,9,10,10),(11,12,10,12,10)):
            self.assertEqual(select({'A':row}),(None,None))

    def test_rank_and_decimal_ties(self):
        rows = {'SOL':(10,12,11,10,10),'ADA':(.1,.12,.11,.1,.1),
                'XRP':(12,13,9,12,10),'DOGE':(1.2,1.3,.9,1.2,1)}
        self.assertEqual(select(rows),('ADA','DOGE'))
        rows.update(SOL=(10,12,12,10,10), XRP=(12,14,9,12,10))
        self.assertEqual(select(rows),('SOL','XRP'))

    def test_no_signal_day_or_future_high(self):
        days = [(1,2,1)]*22
        days[0] = 1,4,1
        days[13] = 1,3,1
        days[20] = 2,7,5
        days[21] = 2,99,5
        self.assertEqual(prior(days,21),(2,7,5,4,3))
        self.assertEqual(prior(days[:21],21),prior(days,21))
        with self.assertRaises(ValueError):
            prior(days,20)

    def test_funding_and_fees(self):
        j = (BEGIN-START)//STEP
        px = [100.]*(j+98)
        px[j+97] = 105.
        rates = {BEGIN:.99,BEGIN+DAY//3:.01,BEGIN+2*DAY//3:-.02,BEGIN+DAY:.03}
        for side in (-1,1):
            t,end,r7,r14,s = trade('SOL',BEGIN,side,px,rates)
            self.assertEqual((t,end,s),(BEGIN+STEP,BEGIN+STEP+DAY,'SOL'))
            for bp,value in ((7,r7),(14,r14)):
                self.assertAlmostEqual(value,(side*3-205*bp/10000)/100)

    def test_last_window_and_lock(self):
        for t in (BEGIN-DAY, END-DAY, LOCK):
            with self.assertRaises(ValueError):
                trade('SOL',t,1,[],{})
