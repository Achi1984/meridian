"""Synthetic verification for M19.174."""
import unittest
from dependence175 import compare, WEEK, DAY
from history import LOCK

T = 1704067200000  # Monday 2024-01-01 UTC


def rows(values):
    return [(T+i*WEEK,v) for i,v in enumerate(values) if v is not None]


class Dependence(unittest.TestCase):
    def test_loss_and_overlap(self):
        data = dict(algo=rows([-3,-2,1,2,3,4,5]),long=rows([-1,2,3,4,5,6,7]),short=[])
        results = compare(data,T,T+8*WEEK)
        self.assertEqual([(r['a'],r['b']) for r in results],
                         [('algo','long'),('algo','short'),('long','short')])
        r = results[0]
        self.assertEqual((r['n'],r['joint'],r['both_loss']),(8,7,1))
        self.assertEqual((r['b_wins_on_a_loss'],r['b_net_on_a_loss']),(1,1))
        self.assertEqual((r['overlap_top5'],r['b_ex_a5']),(5,1))
        self.assertIsNone(results[1]['corr_all'])

    def test_zero_joint_and_gap(self):
        data = dict(algo=rows([0,2,None,3]),long=rows([0,-2,10,None]),short=[])
        r = compare(data,T,T+4*WEEK)[0]
        self.assertEqual(r['joint'],2)
        self.assertAlmostEqual(r['corr_joint'],-1)
        self.assertGreater(r['corr_all'],-1)
        self.assertIsNone(r['overlap_top5'])

    def test_window_and_simultaneous_exits(self):
        data = dict(algo=[(T,-9),(T+DAY,2),(T+DAY,-2),(T+WEEK,3),(T+2*WEEK,11)],
                    long=rows([2,5]),short=[])
        r = compare(data,T+DAY,T+2*WEEK)[0]
        self.assertEqual((r['n'],r['joint'],r['trades_a'],r['net_a']),(2,1,3,3))
        self.assertIsNone(r['corr_joint'])

    def test_tied_weeks(self):
        r = compare(dict(algo=rows([1]*6),long=rows([1,1,1,1,1,9]),short=[]),T,T+6*WEEK)[0]
        self.assertEqual((r['b_ex_a5'],r['overlap_top5']),(9,4))

    def test_cutoff(self):
        data = dict(algo=[],long=[],short=[])
        compare(data,LOCK-DAY,LOCK)
        with self.assertRaises(ValueError):
            compare(data,LOCK-DAY,LOCK+1)
        with self.assertRaises(ValueError):
            compare(dict(data,short=[(LOCK,1)]),T,T+WEEK)
