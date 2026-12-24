import unittest
from datetime import date, timedelta
from volume60 import prior_ratio, profile


class PriorVolumeTest(unittest.TestCase):
    def setUp(self):
        self.monday = date(2023,1,2)
        self.volume = {self.monday-timedelta(days=i): 2 if i<=7 else 1 for i in range(1,36)}

    def test_strictly_prior(self):
        self.volume[self.monday] = 1000000
        self.volume[self.monday+timedelta(days=1)] = 1000000
        self.assertEqual(prior_ratio({'A': self.volume},self.monday),(2,1))

    def test_missing_and_median(self):
        gap = self.volume.copy()
        del gap[self.monday-timedelta(days=35)]
        coins = {'A':self.volume,'B':gap,'C':dict.fromkeys(self.volume,100),
                 'D':dict.fromkeys(self.volume,0)}
        self.assertEqual(prior_ratio(coins,self.monday),(1.5,2))
        with self.assertRaises(ValueError):
            prior_ratio({'B':gap},self.monday)

    def test_equal_is_not_acceleration(self):
        first = date(2022,12,26)
        q = {first+timedelta(days=i):5 for i in range(-35,206*7)}
        rows = [dict(basket='old',week=(first+timedelta(weeks=i)).strftime('%G-%V'),
                     pause7=i-10) for i in range(206)]
        weekly, summary = profile({'A':q},'old',rows)
        self.assertEqual(sum(r['signal'] for r in weekly),0)
        self.assertEqual(summary[0]['weeks'],5)
        self.assertEqual(summary[0]['net'],sum(range(191,196)))
        with self.assertRaises(ValueError):
            profile({'A':q},'old',rows[1:])
