import unittest
from events140 import signal,windows,pd
from report140 import stats


class Tests(unittest.TestCase):
    def test_side(self):
        for side,d in [('sell',1),('buy',-1)]:
            self.assertEqual(signal([(t,side,1) for t in (59,1,0)]),d)
            self.assertEqual(signal([(t,side,1) for t in (60,1,0)]),0)
            self.assertEqual(signal([(t,side,1) for t in (0,0,1)]),0)

    def test_dominance(self):
        a=[(t,'buy',1) for t in (1,2,3)]
        self.assertEqual(signal(a+[(4,'sell',3)]),0)
        self.assertEqual(signal(a+[(4,'sell',4)]),0)

    def test_receipt(self):
        r=dict(exchange='binance-futures',symbol='BTCUSDT',side='buy',price=1,amount=1,timestamp=0,local_timestamp=1)
        self.assertEqual(windows(pd.Timestamp(0),[r,dict(r,local_timestamp=900000000)])[0],[(0,'buy',1)])

    def test_sizing(self):
        self.assertAlmostEqual(stats([.1,-.1])['pct'],-.0001)
