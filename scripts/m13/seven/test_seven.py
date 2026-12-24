import unittest
from datetime import date
from types import SimpleNamespace
import numpy as np
from study import trigger,signal
from book import simulate


class Tests(unittest.TestCase):
    def setUp(self):
        self.r=SimpleNamespace(day=date(2025,1,1),coin='A',volM=10,oi=0,fundingBP=0,
            high=np.ones(7200),price=np.ones(7201),carry=np.zeros(7201),alarm=60)

    def test_trigger(self):
        a=np.ones((61,6))
        a[45:60,4]=2
        a[59,3]=1.05
        self.assertEqual(trigger(a),60)
        a[30:45,4]=0
        self.assertIsNone(trigger(a))

    def test_limits(self):
        a=signal(self.r,'base')
        self.r.coin='B'
        stats,ledger=simulate([signal(self.r,'base'),a],10)
        self.assertEqual(stats['same_day'],1)
        self.assertEqual(ledger[0]['coin'],'A')
        self.assertAlmostEqual(ledger[0]['planned'],5)

    def test_stop_first(self):
        self.r.high[59]=1.1
        self.r.price[60]=1.2
        self.assertEqual(signal(self.r,'squeeze').stop,(60,1.2,'stop'))

    def test_missing(self):
        self.assertIsNotNone(signal(self.r,'all'))
        self.r.oi=np.nan
        self.assertIsNone(signal(self.r,'all'))
        self.assertIsNotNone(signal(self.r,'volume'))
