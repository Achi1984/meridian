import math
import unittest
from unittest.mock import patch

import numpy as np
from history import LOCK
from phase130 import phase, preceding, weeks_by_day, daily, diagnostics, START, DAY, QUARTER


class TestPhase(unittest.TestCase):
    def test_exact_thresholds_and_zero(self):
        zero = [0.]*28
        for sign,label in [(1,'bull'),(-1,'bear'),(0,'sideways')]:
            self.assertEqual(phase(zero, [sign]+zero[1:]),(label,float(sign)))
        self.assertEqual(phase([1.]*28,[-1.]*28),('sideways',0.))
        self.assertAlmostEqual(phase([1.e308]*28,[1.e308]*28)[1],math.sqrt(28))

    def test_symmetry(self):
        a,b = list(range(28)),[.02]*28
        x,y = phase(a,b),phase([-v for v in b],[-v for v in a])
        self.assertEqual(x[0],'bull')
        self.assertEqual(y[0],'bear')
        self.assertAlmostEqual(x[1],-y[1])

    def test_malformed(self):
        for v in [None,True,'bad',math.inf,math.nan]:
            with self.assertRaises(ValueError):
                phase([v]+[0]*27,[0]*28)
        for n in (27,29):
            with self.assertRaises(ValueError):
                phase([0]*n,[0]*28)
        with self.assertRaises(ValueError):
            preceding([0]*30,[0]*29)

    def test_no_lookahead(self):
        a,b = [0.]*42,[0.]*42
        t = START+28*DAY
        original = weeks_by_day(a,b)[t]
        a[28:35] = [.1]*7
        changed = weeks_by_day(a,b)[t]
        self.assertEqual(original[:3],changed[:3])
        self.assertEqual(changed[1:3],('sideways','nonpositive'))
        self.assertAlmostEqual(changed[-1],.35)
        self.assertEqual(weeks_by_day(a,b)[t+DAY][1:3],('bull','up'))
        self.assertEqual([k for k,v in weeks_by_day(a,b).items() if v[-1] is not None],
                         [t,t+7*DAY])

    def test_no_cross_year(self):
        a=[.01]*373
        obs=weeks_by_day(a,a)
        self.assertIsNone(obs[START+364*DAY][-1])
        self.assertAlmostEqual(obs[START+357*DAY][-1],.07)

    def test_closed_days(self):
        a = [.01]*40
        result = preceding(a,a)
        self.assertEqual(min(result),START+28*DAY)
        self.assertEqual(max(result),START+39*DAY)
        self.assertEqual(result[max(result)],(a[11:39],a[11:39]))

    def test_year_lock(self):
        with patch('phase130.np.load') as load:
            load.return_value.__enter__.return_value={'time':np.array([LOCK-QUARTER])}
            with self.assertRaisesRegex(ValueError,'2027'):
                daily()

    def test_transition_counts_and_directions(self):
        with patch('phase130.daily',return_value=([0.]*1085,[0.]*1085)):
            groups=list(diagnostics())
        for year in (2024,2025,2026):
            for method in ('phase28','direction7'):
                rows=[r for r in groups if r['year']==year and r['method']==method]
                transitions=sum(v for row in rows for k,v in row.items() if k.startswith('to_') and v!='')
                self.assertEqual(transitions,sum(r['days'] for r in rows)-1)
                self.assertEqual(sum(r['changes_out'] for r in rows),0)
