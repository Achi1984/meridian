import unittest
from features150 import flags, _inputs, PEERS
from features135 import START, Q
from history import LOCK


class HalfHour(unittest.TestCase):
    def test_strict_boundaries(self):
        same=[1,1,1,0,0]
        self.assertEqual(flags(10,6,10,5,.1,same,same),(False,False,False))
        self.assertEqual(flags(10,4,10,4,-.1,same,same),(False,False,False))
        self.assertEqual(flags(10,6,10,3,-.1,[0]*5,same),(False,True,True))
        self.assertEqual(flags(10,5,10,6,.1,[0]*5,[1,1,0,0,0]),(True,False,False))
        self.assertEqual(flags(10,6,10,3,0.,same,same),(False,False,False))

    def test_invalid(self):
        for v in (0,-1,float('nan'),True):
            with self.assertRaises(ValueError):
                flags(v,0,10,8,.01,[0]*5,[0]*5)
        with self.assertRaises(ValueError):
            flags(10,0,10,11,.01,[0]*5,[0]*5)
        with self.assertRaises(ValueError):
            _inputs(LOCK,{})

    def test_closed_bars(self):
        t=START+9*Q
        series={s:dict(close=[1.]*4+[2.,1.,4.,1.,12.,float('nan')]) for s in ('ALGO',*PEERS)}
        series['ALGO'].update(volume=[0]*5+[3.,4.,5.,6.,float('nan')],
                              buy=[0]*5+[1.,2.,3.,4.,float('nan')])
        self.assertEqual(_inputs(t,series),(7.,3.,11.,7.,2.,[1.]*5,[2.]*5))
