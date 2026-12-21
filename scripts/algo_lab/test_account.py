import json
import unittest
from account import advance, START, DAY, BAR, signal


class Account(unittest.TestCase):
    def setUp(self):
        self.s=json.loads('{"version":"V12.49","market":"ALGO-USDT-SWAP","mode":"paper","start":1797836400000,"next":1797836400000,"initial":1000,"cash":1000,"equity":1000,"position":null,"closed":0,"net":0,"live":false,"tail":null}')
        first=START//DAY*DAY-DAY
        self.i=(START-first)//BAR
        self.b=[dict(time=first+i*BAR,open=100,close=100,low=100,high=100,volume=1) for i in range(self.i+6)]
        self.b[self.i-1].update(high=103,close=99,low=98,volume=2)

    def run_to(self,state,n):
        b=self.b[:self.i+n]
        rates={x['time']:.001 for x in b if not x['time']%(DAY//3)}
        return advance(state,b,rates,8)

    def test_roundtrip(self):
        s,events=self.run_to(self.s,5)
        self.assertAlmostEqual(s['cash'],997.60)
        self.assertEqual(len(events),2)
        self.assertAlmostEqual(events[-1]['funding'],1)
        self.assertIsNone(s['position'])

    def test_optional_failure(self):
        from unittest.mock import patch
        expected,_=self.run_to(self.s,5)
        with patch("research.alternatives",side_effect=ValueError("test")):
            actual,events=self.run_to(self.s,5)
        self.assertEqual(actual,expected)
        self.assertIsNone(events[-1]['shadow'])
        self.assertEqual(events[-1]['shadow_error'],'ValueError')

    def test_warmup(self):
        warm,_=self.run_to(self.s,-1)
        first,_=self.run_to(warm,1)
        self.assertTrue(first['tail'])
        self.assertEqual(self.run_to(first,5)[0],self.run_to(self.s,5)[0])

    def test_restart(self):
        a,_=self.run_to(self.s,2)
        self.assertTrue(a['position'])
        self.assertEqual(self.run_to(a,2),(a,[]))
        b,events=self.run_to(a,5)
        self.assertEqual(b,self.run_to(self.s,5)[0])
        self.assertEqual(len(events),1)
        self.b[self.i]['high']=102
        with self.assertRaises(ValueError):
            self.run_to(a,5)

    def test_no_future(self):
        self.assertTrue(signal(self.b[:self.i],self.i))
        self.assertFalse(self.run_to(self.s,0)[1])

    def test_guards(self):
        with self.assertRaises(ValueError):
            self.run_to(dict(self.s,cash=0),2)
        with self.assertRaises(ValueError):
            advance(self.s,self.b,{},8)
        self.b[-1]['time']-=BAR
        with self.assertRaises(ValueError):
            self.run_to(self.s,6)
