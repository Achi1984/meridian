from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from gt50 import HOUR, early_stop, groups, load_btc, net, regime


class GT50(unittest.TestCase):
    def test_strict_bounds(self):
        for price, expected in [('98',0),('102',0),('102.00001',1),('97.99999',-1)]:
            prices = {0:Decimal(100),168*HOUR:Decimal(price),169*HOUR:Decimal(110)}
            self.assertEqual(regime(prices,168*HOUR),expected)

    def test_close_only(self):
        with TemporaryDirectory() as d:
            f = Path(d)/'btc.csv'
            f.write_text('ts,close\n0,100\n3600,110\n')
            self.assertEqual(load_btc(f), {3600:100,7200:110})
            for bad in ['0,99','7200,99','3600,nan','3600,0']:
                f.write_text('ts,close\n0,100\n'+bad+'\n')
                with self.assertRaises(ValueError):
                    load_btc(f)

    def test_stop_boundary(self):
        self.assertTrue(early_stop(dict(start=0,end=20*HOUR,forced=False)))
        self.assertFalse(early_stop(dict(start=0,end=24*HOUR,forced=False)))
        self.assertFalse(early_stop(dict(start=0,end=0,forced=True)))

    def test_r_accounting(self):
        t = dict(entry=100,exit=95,side=-1,funding=-.1,stop=105)
        self.assertAlmostEqual(net(t,8),(5-.1-.156)/5.16)
        self.assertAlmostEqual(net(t,16),(5-.1-.312)/5.16)

    def test_no_sideways_alignment(self):
        sample = [dict(state=s,side=d,year=2025,fast=False,forced=False,base=1,symbol='A')
                  for s in (-1,0,1) for d in (-1,1)]
        g = list(groups(sample))
        self.assertEqual(len(g),20)
        self.assertEqual([len(g[i][1]) for i in [3,10,11]],[2,2,2])
