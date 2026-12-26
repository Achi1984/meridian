import unittest
from itertools import product
from history import LOCK, M
from cadence import schedule
from capital import quantity, simulate

T = 1651530600000


class TestCadence(unittest.TestCase):
    def test_windows(self):
        for h in (240,300,360,420,480):
            for signals, first in (([T],1), ([T,T+h*M],5)):
                for vols in product((0,1), repeat=7):
                    hits = [i for i in range(first,7) if vols[i]]
                    self.assertEqual(schedule(T,h,signals,vols),
                                     (first == 5,min(hits,default=None)))

    def test_invalid(self):
        for times in ([T,T], [T+1], [T,T+1], [T,LOCK]):
            with self.assertRaises(ValueError):
                schedule(T,240,times,[1]*7)
        with self.assertRaises(ValueError):
            schedule(LOCK-240*M,240,[LOCK-240*M],[1]*7)
        with self.assertRaises(ValueError):
            schedule(T,240,[T],[float('nan')]*7)

    def test_lots(self):
        self.assertEqual(quantity(1000,1,7),990)
        self.assertEqual(quantity(1200,1,14),990)
        self.assertEqual(quantity(750,1,7),740)

    def test_occupancy(self):
        def ledger(lag):
            return simulate([(T,1,{('scheduled',7):(T+(240+lag)*M,-.1)}),
                             (T+240*M,1,{('scheduled',7):(T+480*M,.1)})],7,'scheduled')
        self.assertEqual(ledger(5)['n'],2)
        self.assertEqual(ledger(6)['n'],1)
        self.assertEqual(ledger(5)['net'],-9)
        self.assertEqual(ledger(5)['closed_dd_pct'],9.9)

    def test_weeks(self):
        items = [(T+7*86400000*i,1,{('scheduled',7):(T+7*86400000*i+240*M,.01*(i+1))})
                 for i in range(6)]
        self.assertEqual(simulate(items,7,'scheduled')['without_best5'],9.9)
