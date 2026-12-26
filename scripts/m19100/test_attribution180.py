"""Synthetic attribution tests, no archives or network access."""
from unittest import TestCase

from attribution180 import DAY, STEP, START, explain, metrics
from history import LOCK


class Attribution180(TestCase):
    def setUp(self):
        self.journal = dict(entry=START+STEP,exit=START+STEP+DAY,
                            symbol='ETH',size=1000.,pnl=100.-2.94-20.)
        self.prices = {START+STEP:100.,START+DAY+STEP:110.}
        self.rates = {START:.90,START+DAY//3:.01,START+2*DAY//3:-.02,START+DAY:.03}
        self.prices.update({t:100. for t in self.rates})
        self.phases = {START:'sideways',START+DAY:'bull'}
        self.market = {'ETH':(self.prices,self.rates)}

    def example(self):
        return explain(self.journal,self.phases,self.market,14)

    def test_entering_phase_and_signs(self):
        r = self.example()
        self.assertEqual(r['phase'],'sideways')
        self.assertEqual(r['price'],100.)
        self.assertAlmostEqual(r['fees'],-2.94)
        self.assertAlmostEqual(r['funding'],-20.)
        self.assertAlmostEqual(r['net'],77.06)

    def test_missing_settlement(self):
        del self.rates[START+DAY]
        with self.assertRaises(ValueError):
            self.example()

    def test_disagree_or_locked(self):
        self.journal['pnl'] = 1.
        with self.assertRaises(ValueError):
            self.example()
        self.journal['exit'] = LOCK
        with self.assertRaises(ValueError):
            self.example()

    def test_remove_winners_only(self):
        rows = [dict(exit=START+7*DAY*i,net=v,price=v,fees=0.,funding=0.)
                for i,v in enumerate((5.,10.,-7.,-4.,-3.,-1.))]
        r = metrics(rows)
        self.assertEqual(r['wins'],2)
        self.assertEqual(r['ex1'],-10.)
        self.assertEqual(r['ex3'],-15.)
        self.assertEqual(r['ex5'],-7.)
        self.assertIsNone(metrics(rows[:5])['ex5'])
