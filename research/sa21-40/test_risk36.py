from datetime import datetime,timezone,timedelta
from unittest import TestCase
from risk36 import sizing,Gate

class Limits(TestCase):
    def setUp(self):
        self.g=Gate()
        self.t=datetime(2027,1,1,tzinfo=timezone.utc)
        self.g.observe(self.t,10000)

    def test_size(self):
        self.assertEqual(sizing(10000,10000,10000,100,98,.2),22)
        self.assertEqual(sizing(10000,10000,10000,100,99,.2),30)

    def test_daily(self):
        self.g.observe(self.t+timedelta(hours=1),9900)
        self.g.observe(self.t+timedelta(hours=2),10000)
        self.assertEqual(self.g.request('a',100,98,.2,False),0)
        self.g.observe(self.t+timedelta(days=1),10000)
        self.assertEqual(self.g.request('b',100,98,.2,False),22)

    def test_peak(self):
        self.g.observe(self.t+timedelta(days=1),9000)
        self.g.observe(self.t+timedelta(days=2),10000)
        self.assertEqual(self.g.request('b',100,98,.2,False),0)

    def test_position(self):
        self.assertEqual(self.g.request('a',100,98,.2,True),0)
        self.assertEqual(self.g.request('a',100,98,.2,False),0)

    def test_invalid(self):
        for stop in [-1,0,100,101,float('nan')]:
            with self.assertRaises(ValueError):
                sizing(10000,10000,10000,100,stop,.2)
        with self.assertRaises(ValueError):
            self.g.observe(self.t+timedelta(hours=25),9000)
