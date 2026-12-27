import unittest
from account91 import choose,stress,band
from events51 import exits,marks
import numpy as np


class Replay(unittest.TestCase):
    def test_decide_then_fill(self):
        n=[1.]*289
        n[96]=n[16]=0
        e=exits(n,range(1,290),[1.]*289)
        self.assertEqual(list(e.values()),[96,97,97,97,17,17])
        n[96]=1
        e=exits(n,range(1,290),[1.]*289)
        self.assertEqual(list(e.values()),[96,192,288,288,17,17])

    def test_delay_and_reentry(self):
        rows=[(1,98,'X',3),(97,193,'Y',10),(98,194,'X',1)]
        self.assertEqual(choose(rows,1),([0,2],['','full','']))
        self.assertEqual(choose(rows,3),([0,1,2],['','','']))

    def test_stress(self):
        self.assertEqual(stress([-3,1,2,3,4,5,6]),-2)
        np.testing.assert_array_equal(band([0]*8),[0,0])

    def test_calendar_before_read(self):
        with self.assertRaises(ValueError):
            marks({}, {},1798761600000,7)
