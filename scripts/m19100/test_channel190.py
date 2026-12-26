import unittest
from history import LOCK
from channel190 import events,simulate,START,STEP,DAY,CHANNELS


class Channel(unittest.TestCase):
    def test_strict_and_no_pyramiding(self):
        for n,m in CHANNELS:
            high=[3.]*n+[3.,4.,5.,3.,3.]
            low=[1.]*n+[1.,1.,1.,1.,.5]
            close=[2.]*n+[3.,4.,5.,1.,.5]
            self.assertEqual(events(high,low,close,n,m),[(n+1,1),(n+4,-1)])

    def test_no_terminal_order(self):
        x=[1.]*20+[2.,3.,4.]
        self.assertEqual(events(x,x,x,20,10),[(20,1)])
        self.assertEqual(events(x[:20],x[:20],x[:20],20,10),[])

    def test_fees_carry_and_last_exit(self):
        a,b=START+DAY+STEP,START+2*DAY+STEP
        px={a:1.,b:1.2,b-STEP:1.1}
        rates={a:.9,b-STEP:.01}
        row=simulate([(0,1)],px,rates,START,START+3*DAY,14)
        q=1000/1.0014
        self.assertTrue(row['forced'])
        self.assertAlmostEqual(row['fees'],q*2.2*.0014)
        self.assertAlmostEqual(row['funding'],-q*.011)
        self.assertAlmostEqual(row['net'],q*(.2-.011-2.2*.0014))
        natural=simulate([(0,1),(1,-1)],px,rates,START,START+3*DAY,14)
        self.assertFalse(natural['forced'])
        self.assertEqual(natural['net'],row['net'])

    def test_no_last_entry(self):
        r=simulate([(1,1)],{},{},START,START+3*DAY,7)
        self.assertEqual(r['trades'],0)
        self.assertIsNone(r['ex5'])

    def test_invalid_and_lock(self):
        with self.assertRaises(ValueError):
            events([1],[],[],20,10)
        with self.assertRaises(ValueError):
            events([float('nan')],[1],[1],20,10)
        with self.assertRaises(ValueError):
            simulate([],{},{},START,LOCK,7)
