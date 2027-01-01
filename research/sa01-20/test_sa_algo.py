import unittest
from decimal import Decimal as D
from sa_algo import first, paired, report


def book(t):
    return dict(request=t,asof=t,received=t,asks=[['10','2'],['11','3']],bids=[['9','5']])


class Books(unittest.TestCase):
    def test_vwap(self):
        self.assertEqual(first([book(60000)],0,'asks',5),D('10.6'))
        self.assertEqual(first([book(0)],0,'bids',5),D('9'))

    def test_time(self):
        for b in [book(60001),book(-1),dict(book(0),asof=-1),dict(book(0),received=60001)]:
            with self.assertRaises(ValueError):
                first([b],0,'asks',1)

    def test_no_rescue(self):
        for levels in [[['10','1']],[['8','9']],[['12','1'],['11','9']],[]]:
            with self.assertRaises(ValueError):
                first([book(30),dict(book(10),asks=levels)],0,'asks',5)

    def test_ambiguity(self):
        with self.assertRaises(ValueError):
            first([book(2),book(2)],0,'asks',1)

    def test_fee(self):
        self.assertEqual(paired([book(1),book(2)],1,2,1,'0.5'),D('-10.633'))

    def test_coverage(self):
        r=report()
        self.assertEqual(r['absent_book_legs'],18)
        self.assertIsNone(r['executable_net'])
        self.assertIsNone(r['joint_portfolio'])
        self.assertEqual(r['both_sides'],75)
