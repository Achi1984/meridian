from types import SimpleNamespace
import unittest
import numpy as np
from leg55 import short


class ShortReplay(unittest.TestCase):
    def setUp(self):
        self.b = np.full((168, 4), 100.)
        self.f = np.zeros(169)
        self.r = SimpleNamespace(entry=100., exit=89.)
        self.row = self.r, self.b, self.f, None, 0

    def test_expiry_at_open(self):
        self.f[:] = np.arange(169) * .00001
        for h in (24, 48, 72, 120, 168):
            if h < 168:
                self.b[h] = [95., 140., 90., 100.]
            curve,m = short(self.row,h,7,50)
            self.assertEqual((len(curve),m['hour']),(h+1,h))
            ratio = .95 if h < 168 else .89
            self.assertAlmostEqual(m['net'],250*(1-ratio+self.f[h]-.0007*(1+ratio)))
            if h < 168:
                self.b[h] = 100.

    def test_stop_change_at_six(self):
        self.b[6,1] = 106.
        self.assertEqual(short(self.row,24,7,0,True)[1]['hour'],24)
        self.b[5,1] = 106.
        self.f[5:] = -.003
        curve,m = short(self.row,24,7,0,True)
        self.assertEqual((len(curve),m['hour']),(7,5))
        self.assertAlmostEqual(m['net'],-12.5)
        self.assertAlmostEqual(m['net'],m['price']+m['credit']-m['fees'])
        self.assertEqual(short(self.row,24,7,0)[1]['hour'],24)

    def test_gap_and_slippage(self):
        self.b[7] = 115.
        self.f[7:] = -.005
        self.f[8:] = .08
        _,m = short(self.row,120,14,50,True)
        self.assertEqual(m['hour'],7)
        self.assertAlmostEqual(m['price'],250*(1-1.15*1.005))
        self.assertAlmostEqual(m['credit'],-1.25)
        self.assertLess(m['net'],-25.)

    def test_credit_cap(self):
        self.b[3,1] = 108.
        self.f[3:] = .04
        _,m = short(self.row,24,7,0,True)
        self.assertEqual(m['hour'],3)
        self.assertAlmostEqual(m['price'],-12.5)

    def test_no_extension(self):
        with self.assertRaises(ValueError):
            short((self.r,self.b[:120],self.f[:121],None,0),168,7,0)
        with self.assertRaises(ValueError):
            short((self.r,self.b,self.f[:-1],None,0),168,7,0)
