import math
import unittest
from history import LOCK
from features180 import _day,NAMES,BEGIN,END,DAY


class PriorDay(unittest.TestCase):
    def setUp(self):
        self.data={s:{d:(1.,10.) for d in range(BEGIN-21*DAY,BEGIN,DAY)} for s in (*NAMES,'ALGO')}

    def test_strict_thresholds(self):
        for s in NAMES[:2]:
            self.data[s][BEGIN-DAY]=(2.,10.)
        r=_day(BEGIN,self.data)
        self.assertFalse(r['b'] or r['v'])
        self.data[NAMES[2]][BEGIN-DAY]=(2.,11.)
        r=_day(BEGIN,self.data)
        self.assertTrue(r['b'] and r['v'])
        self.assertEqual(r['returns'],[1.,1.,1.,0.,0.])
        self.assertEqual(r['ratios'],[1.,1.,1.1,1.,1.])

    def test_lags_and_population(self):
        a=self.data['ALGO']
        a[BEGIN-21*DAY]=(.5,10.)
        first=self.data[NAMES[0]]
        first[BEGIN-8*DAY]=(2.,10.)
        first[BEGIN-DAY]=(3.,20.)
        r=_day(BEGIN,self.data)
        self.assertEqual(r['returns'][0],.5)
        self.assertAlmostEqual(r['sigma']['ALGO'],math.log(2)*math.sqrt(19)/20)
        first[BEGIN]=(1000.,2000.)
        self.assertEqual(r,_day(BEGIN,self.data))

    def test_excluded_latest_volume(self):
        for i in range(2,12):
            self.data['ADA'][BEGIN-i*DAY]=(1.,20.)
        self.data['ADA'][BEGIN-DAY]=(1.,30.)
        self.assertEqual(_day(BEGIN,self.data)['ratios'][0],2.)

    def test_lock(self):
        for t in (BEGIN-1,END,LOCK):
            with self.assertRaises(ValueError):
                _day(t,self.data)
