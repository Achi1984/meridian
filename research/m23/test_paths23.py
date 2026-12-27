import unittest
import pandas as pd
import numpy as np
from paths23 import Q,DAY,prior,path,rules,size
from analysis23 import block,stress,split,calendar


class Paths(unittest.TestCase):
    def test_partial_next_open(self):
        x=[0.]*96
        x[15],x[16],x[95]=10,-2,4
        self.assertEqual(rules(x,1)['partial'],1)
        x[15]=0
        self.assertEqual(rules(x,.5)['scaled_partial'],2)

    def test_completed_closes(self):
        t=30*DAY+Q
        bars={t-2*Q-i*DAY:(1,1,1,i+1,1) for i in range(21)}
        bars[t-Q]=(1,1,1,999,1)
        self.assertEqual(prior(bars,t),list(range(21,0,-1)))

    def test_funding(self):
        b={i*Q:(100,100,100,100,1) for i in range(97)}
        v=path(b,{0:1,96*Q:.01},0,7)[0]
        self.assertAlmostEqual(v[-2],-.14)
        self.assertAlmostEqual(v[-1],-1.14)

    def test_year(self):
        a,b=split([1,1,1],[2,2])
        self.assertEqual((a,b),(1.5,-2.5))

    def test_vol(self):
        self.assertEqual(size([1.]*21),0)
        self.assertEqual(size([1,1.001]*10+[1]),1)
        with self.assertRaises(ValueError):
            size([1]*20)

    def test_week_crossing(self):
        g=pd.DataFrame(dict(entry=[3*DAY+Q],exit=[4*DAY+Q],m240=[1],m255=[2],partial=[3]))
        grid=pd.period_range('1970-01-04','1970-01-05',freq='W-SUN')
        np.testing.assert_equal(calendar(g,'partial',grid).values,[1,2])

    def test_stress(self):
        self.assertEqual(stress([1,2,3,4,5,6,-3]),-2)
        np.testing.assert_allclose(block([1]*10),[1,1])
