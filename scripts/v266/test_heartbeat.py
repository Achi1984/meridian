import unittest
from unittest.mock import patch
import json
from heartbeat266 import sample


class Pulse(unittest.TestCase):
    def setUp(self):
        t=1797844417
        self.s=dict(start=1797800167,mode='paper',asof=t,reported=t,missing=83,
            accounts={k:dict(arm=k,initial=1000,threshold=v)
            for k,v in zip(('V2','V3','V4','V5'),(None,.5,.3,.75))})
        self.c=dict(base=dict(asof=t,start=1797800167,depth_test=dict(last=t)),
                    V3=dict(last=t),V4=dict(last=t),V5=dict(last=t))
    def read(self,t=1797844441):
        with patch('heartbeat266.time.time',return_value=t), patch('heartbeat266.Path.read_text',
                  side_effect=[json.dumps(self.s),json.dumps(self.c)]):
            return sample()
    def test_valid(self):
        self.assertEqual(self.read(),[1797844441]+[1797844417]*5+[83])
    def test_stale(self):
        with self.assertRaises(ValueError):
            self.read(1797844597)
    def test_lag(self):
        self.c['V5']['last']-=1
        with self.assertRaises(ValueError):
            self.read()
    def test_other(self):
        self.s['accounts']['V3']['threshold']=.75
        with self.assertRaises(ValueError):
            self.read()
