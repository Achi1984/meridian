"""Synthetic timing and missing-data tests for M19 protection."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from history import LOCK, M
from protect140 import CHECKS, flag, protections

T = 1704067200000


class Protection(unittest.TestCase):
    def setUp(self):
        self.oi = {T+25*M:12, T+55*M:10}
        self.vol = {T+i*M:(2 if i<30 else 1) for i in range(60)}

    def test_strict_comparisons(self):
        self.assertTrue(flag(T,60,self.oi,self.vol))
        self.oi[T+55*M] = 12
        self.assertFalse(flag(T,60,self.oi,self.vol))
        self.oi[T+55*M] = 10
        self.vol[T+30*M] += 30
        self.assertFalse(flag(T,60,self.oi,self.vol))

    def test_half_open_and_no_future(self):
        self.vol[T+60*M] = 900
        self.oi[T+60*M] = 9999
        self.assertTrue(flag(T,60,self.oi,self.vol))
        self.vol[T+59*M] = 900
        self.assertFalse(flag(T,60,self.oi,self.vol))

    def test_exact_minutes(self):
        self.assertIsNone(flag(T,60,{},self.vol))
        self.oi[T+55*M] = 13
        del self.vol[T]
        self.assertIsNone(flag(T,60,self.oi,self.vol))

    def test_later_windows(self):
        for k in CHECKS:
            shift = (k-60)*M
            self.assertTrue(flag(T,k,{t+shift:v for t,v in self.oi.items()},
                                 {t+shift:v for t,v in self.vol.items()}))

    def test_keys_and_lock(self):
        with TemporaryDirectory() as tmp:
            self.assertEqual(protections(Path(tmp),[(T+5*M,)]),{(T,k):None for k in CHECKS})
            with self.assertRaises(ValueError):
                protections(Path(tmp),[(LOCK-175*M,)])
            with self.assertRaises(ValueError):
                protections(Path(tmp),[(T+5*M,)]*2)
