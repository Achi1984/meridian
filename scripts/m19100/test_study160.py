import unittest
from study160 import snapshot,START,STEP


class ClosedBars(unittest.TestCase):
    def test_future_and_grid(self):
        bars=[dict(time=START+i*STEP,open=10,close=10,low=9,high=11,volume=1) for i in range(97)]
        d=START+96*STEP
        original=snapshot(bars,d)
        bars[96]['high']=999
        self.assertEqual(original,snapshot(bars,d))
        self.assertFalse(original['spread'])
        bars[95]['time']+=STEP
        with self.assertRaises(ValueError):
            snapshot(bars,d)

    def test_veto(self):
        bars=[dict(time=START+i*STEP,open=10,close=10,low=9,high=11,volume=100) for i in range(96)]
        for b in bars[88:]:
            b.update(open=15,low=14,high=16,close=15)
        bars[87].update(high=16,close=15)
        info=snapshot(bars,START+96*STEP)
        self.assertEqual(info['shape'],'P')
        self.assertTrue(info['spread'] and info['hlc3'])
