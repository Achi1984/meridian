import unittest
from history import LOCK
from profile160 import shape,area,profile


def bar(lo,hi,vol=1):
    return dict(open=lo,high=hi,low=lo,close=hi,volume=vol)


class Profiles(unittest.TestCase):
    def test_p_and_b(self):
        up=[bar(10,20)]*8+[bar(16,19)]*8
        self.assertEqual(shape(up),'P')
        down=[dict(bar(10,20),open=20,close=10)]*8+[bar(11,14)]*8
        self.assertEqual(shape(down),'b')
        up[-1]=bar(15,19)
        self.assertEqual(shape(up),'neutral')

    def test_d_and_strict_range(self):
        sample=[bar(10,20)]*8+[bar(16,26)]*8
        self.assertEqual(shape(sample),'neutral')
        sample[-1]=bar(10,14)
        self.assertEqual(shape(sample),'D')

    def test_ties_and_threshold(self):
        self.assertEqual(area([3,4,3]),(1,0,1))
        self.assertEqual(area([5,5,0]),(0,0,1))
        self.assertEqual(area([1,7,2]),(1,1,1))
        self.assertEqual(area([2,0,8]),(2,2,2))

    def test_floor_and_typical(self):
        bars=[bar(1,25,0)]*95+[bar(2,4,6)]
        p,l,h,w=profile(bars)
        self.assertEqual((p,l,h,w[1:4]),(2.5,2.,5.,[2.,2.,2.]))
        self.assertEqual(sum(w),6)
        self.assertEqual(profile(bars,True)[:3],(3.5,3.,4.))
        bars[-1]=bar(25,25,1)
        self.assertEqual(profile(bars)[:3],(24.5,24.,25.))

    def test_invalid_and_lock(self):
        for v in ([0],[-1,3],[float('nan')],[]):
            with self.assertRaises(ValueError):
                area(v)
        with self.assertRaises(ValueError):
            profile([bar(1,2)]*95)
        with self.assertRaises(ValueError):
            shape([dict(bar(1,2),time=LOCK)]*16)
