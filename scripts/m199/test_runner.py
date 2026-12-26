from test_paper import T,snap
from paper import tick,start
from runner import step,pack,unpack
import unittest
from unittest.mock import patch
class Runner(unittest.TestCase):
    def test_roundtrip(self):
        old=pack(tick(start(T-1),snap(5)))
        self.assertEqual(pack(unpack(old)),old)
        with self.assertRaises(ValueError):unpack(old.replace('1000.00','1001.00'))
        with patch('feeds.snapshot',return_value=snap(240)),patch('builtins.print'):
            new=step(old)
            a=unpack(new)['accounts']
            self.assertEqual(len(a['Control']['trades']),1)
            self.assertIsNotNone(a['OI']['position'])
            self.assertEqual(step(new),new)
    def test_reset(self):
        with self.assertRaises(ValueError):step('')
