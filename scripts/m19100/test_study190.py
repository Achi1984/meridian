import unittest
from study190 import overlap
from history import LOCK

class Overlap(unittest.TestCase):
    def test_components(self):
        a=[(1,2,0,.1,'ETH'),(2,3,0,.2,'SOL'),(3,4,0,.3,'ADA')]
        b=[(1,2,0,.2,'ETH'),(2,3,0,.3,'XRP'),(4,5,0,.4,'ADA')]
        s=overlap(a,b,14)
        for k in ('same','only_binance','only_okx','different_coin'):
            self.assertEqual(s[k],1)
        self.assertAlmostEqual(s['matched_delta_per_500'],50)
        self.assertAlmostEqual(s['other_delta_per_500'],100)

    def test_bad_rows(self):
        for rows in [[(1,2,0,0,'ETH')]*2,[(1,LOCK,0,0,'ETH')],[(2,1,0,0,'ETH')]]:
            with self.assertRaises(ValueError):
                overlap([],rows,7)
