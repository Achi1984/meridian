import unittest
from audit110 import peak,seconds,classify,table,events


class Audit(unittest.TestCase):
    def test_bounds(self):
        self.assertEqual(peak([60,0,59,59]),2)
        self.assertEqual(peak([0,2,59]),3)
        self.assertEqual(peak([]),0)

    def test_receipt(self):
        row=dict(exchange='binance-futures',symbol='BTCUSDT',side='buy',timestamp=0,local_timestamp=0)
        data=[row,dict(row,local_timestamp=900000000),dict(row,timestamp=-1)]
        self.assertEqual(seconds(data,'1970-01-01'),dict(buy=[0],sell=[]))

    def test_direction(self):
        for s in (-1,1):
            e=dict(date='x',side=s,btc15='100',threshold='100',outside=0,reason='observed',failed72='0')
            o=dict(e,oi05='10',oi15='10',rising=0)
            a=classify(e,o)
            self.assertEqual((a['back15'],a['down']),(1,0))
            e.update(btc15=str(100+s),outside=1)
            self.assertEqual(classify(e,o)['back15'],0)
            o.update(oi15='9')
            self.assertEqual(classify(e,o)['down'],1)
            with self.assertRaises(ValueError):
                classify(e,dict(o,oi15='NaN'))

    def test_schedule(self):
        x=events()
        self.assertEqual(len(x),122)
        self.assertEqual(sum(r['reason']=='observed' for r in x),121)
