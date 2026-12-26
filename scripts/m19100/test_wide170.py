"""Intrabar boundaries for M19.166. No network or private data."""
from unittest import TestCase
from history import LOCK
from wide170 import flags, contract, day, period, START, STEP


class Wide(TestCase):
    def setUp(self):
        self.bars = [dict(time=START+i*STEP,open=100.,close=100.,high=101.,low=99.)
                     for i in range(17)]
        self.bars[7].update(close=110.,high=110.)
        for r in self.bars[8:]:
            r.update(low=108.,high=110.,close=109.)
        self.perp = {r['time']:(100.,70. if i<14 else 60.,100.+i)
                     for i,r in enumerate(self.bars)}

    def test_completed_and_no_next_bar(self):
        del self.perp[self.bars[16]['time']]
        self.assertEqual(flags(self.bars,16,self.perp),(True,True,True))
        self.assertEqual(flags(self.bars[:16],16,self.perp),(True,True,True))

    def test_pressure_strict(self):
        self.perp[self.bars[15]['time']] = (100.,40.,115.)
        self.assertEqual(flags(self.bars,16,self.perp),(True,True,False))
        self.perp[self.bars[15]['time']] = (100.,80.,113.)
        self.assertEqual(flags(self.bars,16,self.perp),(True,False,False))

    def test_insufficient_history(self):
        with self.assertRaises(ValueError):
            flags(self.bars,15,self.perp)

    def test_symbol_and_period(self):
        self.assertEqual(contract('PEPE'),'1000PEPEUSDT')
        self.assertEqual(contract('ZEC'),'ZECUSDT')
        self.assertEqual(period(START),'2026-10')
        self.assertEqual(period(1796083200000),'2026-12-01')
        with self.assertRaises(ValueError):
            day(LOCK)
