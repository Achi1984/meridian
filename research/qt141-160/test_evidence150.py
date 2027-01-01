import unittest
from evidence150 import audit,inputs


class Checks(unittest.TestCase):
    def setUp(self):
        self.data,self.legs=inputs()
        self.sample=next(iter(self.data['observations'].values()))

    def test_book_separation(self):
        r=audit(self.data,self.legs)
        self.assertAlmostEqual(r['paper_net_usdt'],68.418500285)
        self.assertEqual([x['within_1000_before_fees'] for x in r['separate_probes'].values()],[True,False])
        self.assertEqual(r['verified_fills'],0)
        self.assertIsNone(r['execution_kelly'])

    def test_new_fill(self):
        self.legs[0]['exchange_fill']='0.10'
        with self.assertRaises(ValueError):
            audit(self.data,self.legs)

    def test_clock(self):
        self.sample['algo']['raw']['received']=self.sample['slot']-1
        with self.assertRaises(ValueError):
            audit(self.data,self.legs)

    def test_insufficient_book(self):
        del self.sample['algo']['raw']['book']['asks'][1:]
        with self.assertRaises(ValueError):
            audit(self.data,self.legs)

    def test_fees(self):
        next(iter(self.data['events'].values()))[0]['net']+=.01
        with self.assertRaises(ValueError):
            audit(self.data,self.legs)
