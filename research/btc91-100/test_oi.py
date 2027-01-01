import unittest
from oi100 import pair,depth
from snapshots import summarize

D='2026-01-01'

class Checks(unittest.TestCase):
    def test_exact(self):
        rows=[dict(create_time=D+' 00:'+t+':00',symbol='BTCUSDT',sum_open_interest=v)
              for t,v in [('15','2.000000000000000001'),('05','2'),('20','1')]]
        a,b=pair(rows,D)
        self.assertGreater(b,a)
        self.assertIsNone(pair(rows[:1],D))
        self.assertIsNone(pair(rows+rows,D))
        for x in ('NaN','inf','0','-1','bad'):
            rows[0]['sum_open_interest']=x
            self.assertIsNone(pair(rows,D))

    def test_depth_before(self):
        rows=[dict(timestamp=D+' 00:'+t,percentage=p,notional=v)
              for t in ('14:50','15:00') for p,v in [('-1.00','11'),('1','12')]]
        self.assertEqual(depth(rows,D),(D+' 00:14:50',11,12))
        self.assertEqual(depth(rows[1:],D),(None,None,None))

    def test_unknown(self):
        self.assertIsNone(summarize([],D)['sell_usdt'])

    def test_receipt(self):
        t=1767225600000000
        row=dict(exchange='binance-futures',symbol='BTCUSDT',timestamp=t,local_timestamp=t,
                 price='100',amount='2',side='buy')
        self.assertEqual(summarize([row,dict(row,local_timestamp=t+900000000)],D)['buy_usdt'],200)
