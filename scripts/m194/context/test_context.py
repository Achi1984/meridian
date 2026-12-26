import unittest
from context import oi_group,liquidation,last_rate,day,MIN,END
class Tests(unittest.TestCase):
    def test_strict_lag(self):
        self.assertEqual(oi_group({0:1,60*MIN:2,65*MIN:.1},65*MIN),'up')
        self.assertEqual(oi_group({0:2,65*MIN:1},65*MIN),'missing')
        self.assertEqual(oi_group({0:2,60*MIN:1},65*MIN),'down')
    def test_known_rate(self):
        self.assertEqual(last_rate({0:-1,1:1},[0,1],1),'negative')
        self.assertEqual(last_rate({0:-1},[0],481*MIN),'missing')
    def test_only_preentry(self):
        t=3600000
        def row(ts,recv):
            return dict(exchange='binance-futures',symbol='ALGOUSDT',timestamp=ts,local_timestamp=recv,side='buy')
        self.assertEqual(liquidation([row(0,0),row(-1,0),row(1,t*1000),row(t*1000,t*1000)],t),(1,0))
    def test_cutoff(self):
        self.assertRaises(ValueError,day,END)
