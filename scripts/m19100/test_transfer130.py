"""M19.128. Small synthetic tests, no network or market archive needed."""
import unittest
from history import LOCK, M
from transfer130 import COINS, FIRST, END, STEP, START, recovery, select


class TransferRecovery(unittest.TestCase):
    def setUp(self):
        self.i = (FIRST-START)//STEP
        self.tables = {s:[100.]*(self.i+1) for s in (*COINS,'ALGO')}
        for s in ('BTC','ETH'):
            self.tables[s][self.i-5] = 90.

    def test_only_closed_bars(self):
        self.assertTrue(recovery(self.tables,FIRST))
        for series in self.tables.values():
            series[-1] = float('nan')
        self.assertTrue(recovery(self.tables,FIRST))

    def test_strict_boundary(self):
        self.tables['BTC'][self.i-1] = 90.
        self.assertFalse(recovery(self.tables,FIRST))
        for coin in ('BTC','ETH'):
            self.tables[coin][self.i-5] = 100.
            self.tables[coin][self.i-1] = 101.
        self.assertFalse(recovery(self.tables,FIRST))

    def test_selection_before_occupancy(self):
        a,b = [(FIRST+i*STEP+5*M,FIRST+(16+i)*STEP,.1,.09) for i in (0,1)]
        rows = [(False,a),(True,b)]
        self.assertEqual(select(rows,FIRST,END,False),([a],2))
        self.assertEqual(select(rows,FIRST,END,True),([b],1))

    def test_reset_and_end(self):
        a,b = [(FIRST+i*STEP+5*M,FIRST+(16+i)*STEP,.1,.09) for i in (0,1)]
        rows = [(True,a),(True,b)]
        self.assertEqual(select(rows,FIRST+STEP,END,False),([b],1))
        self.assertEqual(select(rows,FIRST,a[1],False),([],0))

    def test_vienna_guard(self):
        with self.assertRaises(ValueError):
            recovery(self.tables,LOCK)
        with self.assertRaises(ValueError):
            select([(True,(FIRST+5*M,LOCK,0.,0.))],FIRST,END,True)
