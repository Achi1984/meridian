import tempfile
import unittest
from cascade225 import S, WINDOWS, audit, drop, simulate

A=WINDOWS[0][1]
B=A+14*S
SHOCK=(100,100,97,97,1)


class TestCascade(unittest.TestCase):
    def setUp(self):
        self.bars={i:(100,100,100,100,1) for i in range(A,B,S)}
        self.bars[A]=SHOCK

    def test_exact_threshold(self):
        self.assertTrue(drop(0.1,0.097))
        self.assertFalse(drop(100,97.000001))

    def test_delay_hold_reserve_overlap(self):
        self.bars[A+S]=SHOCK
        self.bars[A+2*S]=(90,92,90,91,1)
        self.bars[A+6*S]=(99,100,98,100,1)
        row,trades=simulate(self.bars,A,B,14)
        self.assertEqual((row['signals'],row['busy'],row['n']),(2,1,1))
        t=trades[0]
        self.assertEqual((t['buy'],t['sell'],t['exit_ms']),(90,99,A+6*S))
        self.assertAlmostEqual(t['notional']*1.0014,1000)
        self.assertAlmostEqual(t['pnl'],1000*(1.1*.9986/1.0014-1))
        self.assertIsNone(row['ex5'])

    def test_gaps(self):
        del self.bars[A+2*S]
        self.bars[B-S]=SHOCK
        row,trades=simulate(self.bars,A,B,7)
        self.assertEqual((row['no_entry_days'],row['gap_days'],row['boundary'],trades),(1,1,1,[]))
        self.bars[A+2*S]=SHOCK
        del self.bars[A+6*S]
        with self.assertRaises(ValueError):
            simulate(self.bars,A,B,7)

    def test_missing_and_lock(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(audit(tmp).get(('BTCUSDT','2023-01-01')))
        with self.assertRaises(ValueError):
            simulate(self.bars,A,1798761600000,7)
