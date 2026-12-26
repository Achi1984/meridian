import unittest
from diagnostics195 import stats
from history import LOCK

T = 1704067200000
W = 604800000


class Diagnostics(unittest.TestCase):
    def test_partial_and_full(self):
        d = stats([(T,-6),(T+1,1),(T+W,-5),(T+2*W,-5)],
                  [(T,3),(T+W,5),(T+2*W,-1),(T+3*W,-6)])
        self.assertEqual((d['base_loss'],d['short_loss'],d['both_loss'],d['joint_loss']),(3,2,1,3))
        self.assertEqual((d['covered'],d['fully_offset'],d['short_on_base_loss']),(2,1,7))
        self.assertEqual((d['worst_joint'],d['worst_week']),(-6,'2024-W03'))

    def test_union(self):
        d = stats([(T,10)],[(T+9*W,7)])
        self.assertEqual(d['active_weeks'],2)
        self.assertAlmostEqual(d['corr'],-1.)

    def test_undefined(self):
        d = stats([],[])
        for name in ('worst_week','worst_joint','corr'):
            self.assertIsNone(d[name])
        self.assertIsNone(stats([(T,3),(T+W,-1)],[])['corr'])
        self.assertEqual(d['short_on_base_loss'],0.)

    def test_lock(self):
        with self.assertRaises(ValueError):
            stats([],[(LOCK,1)])
