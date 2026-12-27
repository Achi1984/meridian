from unittest import TestCase
from unittest.mock import patch
from replay50 import D,paid,price,verify
import archive49
from tempfile import TemporaryDirectory

class Tests(TestCase):
    def test_funding_boundary(self):
        self.assertEqual(paid([2],1,2,D(10),-1,{1:D('.4'),2:D('.1')},{2:D(5)}),-5)
    def test_shifted_funding(self):
        with self.assertRaises(ValueError):paid([],1,2,10,1,{1:1,2:1},{})
    def test_missing_other(self):
        with self.assertRaises(ValueError):verify({}, {})
    def test_no_catalog(self):
        with TemporaryDirectory() as d,self.assertRaises(ValueError):archive49.run(d)
    def quote(self,t,lots):
        with patch('replay50.after_book',return_value=({'asks':{D(11):1,D(12):1},'bids':{D(9):1}},t)):
            return price('ALGO',dict(direction=1,lots=lots,base=str(lots*10),leg='entry'),1,dict(file='test'))
    def test_strictly_later(self):
        with self.assertRaises(ValueError):self.quote(1,1)
    def test_short_depth(self):
        with self.assertRaises(ValueError):self.quote(2,3)
    def test_multilevel(self):
        x=self.quote(2,2)
        self.assertEqual((x['value'],x['fee'],x['impact']),(230,D('.161'),30))
