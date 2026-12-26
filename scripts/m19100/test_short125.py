from decimal import Decimal
from unittest import TestCase

from history import LOCK
from short125 import select, short_row, DAY, END, START, STEP


class ShortTests(TestCase):
    def test_exact_threshold_tie_and_flat_finish(self):
        self.assertEqual(select({'XRP':(100,111,105), 'ADA':(.2,.21,.21)}),('ADA',True))
        self.assertEqual(select({'SOL':(100,105,104.99999)}),(None,False))

    def test_no_runner_up(self):
        self.assertEqual(select({'ADA':(100,108,107),'ETH':(100,104,108)}),('ETH',False))

    def test_fees_and_funding(self):
        t = START+DAY+STEP
        end = t+48*STEP
        result = short_row(t,100,95,[(t,100,.9),(t+STEP,90,.01),
                                     (end,95,-.01),(end+STEP,80,.7)])
        self.assertEqual(result[:2],(t,end))
        # Independent 10-unit cash ledger. Sell 10 at 100, cover at 95.
        for value,bp in zip(result[2:],(7,14)):
            fee = Decimal(bp)/10000
            cash = 1000*(1-fee)-950*(1+fee)+Decimal('9')-Decimal('9.5')
            self.assertAlmostEqual(value,float(cash/1000))

    def test_signs(self):
        t = START+DAY+STEP
        flat = short_row(t,100,100,[])[2]
        self.assertAlmostEqual(flat,-.0014)
        self.assertLess(short_row(t,100,101,[])[2],flat)
        self.assertGreater(short_row(t,100,100,[(t+STEP,100,.01)])[2],flat)
        self.assertLess(short_row(t,100,100,[(t+STEP,100,-.01)])[2],flat)

    def test_time_and_duplicate_guards(self):
        t = END-DAY+STEP
        self.assertEqual(short_row(t,100,100,[])[1],END-DAY+49*STEP)
        for ts in (START-STEP,START+2*STEP,END+STEP,LOCK):
            with self.assertRaises(ValueError):
                short_row(ts,100,100,[])
        for events in ([(LOCK,100,0)],[(t,100,0)]*2):
            with self.assertRaises(ValueError):
                short_row(t,100,100,events)
