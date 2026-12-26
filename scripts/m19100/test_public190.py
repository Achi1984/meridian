import unittest
from public190 import stamp,money,parse,describe


class Public(unittest.TestCase):
    def test_invalid_archive(self):
        with self.assertRaises(ValueError):
            parse(b'[]')

    def test_cutoff(self):
        with self.assertRaises(ValueError):
            stamp('1/1/2027 9:00:00 AM')

    def test_negative_usd(self):
        self.assertEqual(money('($1,045.00)'),-1045)

    def test_overlapping_clock(self):
        a=stamp('1/2/2025 9:48:00 AM')
        s=describe([(a,a,'Short',money('($305.00)'),1)],'all','Short',{'win':255,'loss':-305,'qty':1})
        self.assertEqual((s['typical_hits'],s['same_timestamp'],s['closed_dd_usd']),(1,1,305))
