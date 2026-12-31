import unittest
from execution import audit,first_quote,overlap
from minutes import read,ms

class Checks(unittest.TestCase):
    def test_receipts(self):
        rows,spans=audit()
        self.assertEqual(len(rows),79)
        self.assertEqual(len({(r['start'],r['strategy'],r['leg']) for r in rows}),79)
        self.assertEqual(len(spans),39)
        self.assertTrue(all(r['delay_min']>0 and r['quote_price'] is None and r['exchange_fill'] is None for r in rows))
        self.assertTrue(all(r['minute_open'] and r['minute_open']>0 for r in rows))
        self.assertEqual(overlap(spans),(2100,17.25,7.5))
    def test_sides(self):
        q=dict(instrument='X',exchange=11,received=12,bid=1,ask=2,bid_units=4,ask_units=2)
        def price(d,n,*rows):
            return first_quote(rows,'X',10,d,n,3)
        self.assertEqual(price(1,2,q),2)
        self.assertEqual(price(-1,4,q),1)
        self.assertIsNone(price(1,3,q,dict(q,received=13,ask_units=8)))
        for bad in [dict(exchange=9),dict(received=14),dict(bid=2),dict(ask=float('nan')),dict(instrument='Y')]:
            self.assertIsNone(price(1,1,dict(q,**bad)))
    def test_overlapping_edges(self):
        self.assertEqual(overlap([(0,2,'ALGO-120',1000),(2,5,'ALGO-240',1000)]),(1000,0,0))
    def test_control_open(self):
        bars=read('reference.json')
        for r in audit()[0]:
            if r['leg']!='entry':
                continue
            asset=r['strategy'].split('-')[0]
            x=bars[f"{asset}:{r['start']}"]
            self.assertEqual(int(x[0]),r['start'])
            self.assertEqual(x[-1],'1')
            self.assertGreater(float(x[5]),0)
            self.assertAlmostEqual(r['reference'],float(x[1])*(1+0.0005*r['side']*(asset=='WLD')))
    def test_forward(self):
        from forward import START,WEEK,forward
        self.assertIsNone(forward([],START+100,'v1')['net'])
        item=dict(start=START,end=START+WEEK,rules='v1',complete=True,unverified_legs=0,net=-1)
        self.assertEqual(forward([item],START+WEEK,'v1')['net'],-1)
        for rows in [[],[item,item],[dict(item,rules='v2')],[dict(item,unverified_legs=1)],[dict(item,start=START-1)]]:
            with self.assertRaises(ValueError):
                forward(rows,START+WEEK,'v1')
