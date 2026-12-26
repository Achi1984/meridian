import unittest
from shocks import *


class Shocks(unittest.TestCase):
    def test_lock(self):
        guard(datetime.fromtimestamp(LOCK/1000-1, tz=timezone.utc))
        with self.assertRaises(ValueError):
            guard(datetime.fromtimestamp(LOCK/1000, tz=timezone.utc))

    def test_threshold(self):
        v = np.ones(101)
        v[95:] = (1, 1.5, 1.49, 1.5, 1, 1)
        self.assertEqual(list(np.flatnonzero(flags(v))), [96,98])
        v[99:] = 99
        self.assertEqual(list(np.flatnonzero(flags(v)[:99])), [96,98])
        with self.assertRaises(ValueError):
            flags([0]*100)

    def test_entry(self):
        t = np.arange(105)*STEP
        px = np.full(105, 100.)
        px[96] = 50
        px[101] = 101
        source = np.zeros(105, bool)
        source[96] = source[97] = True
        target = np.zeros(105, bool)
        target[97] = True
        d, shock, r = samples(t,px,source,target,0,t[-1],4)
        self.assertEqual(list(shock), [True,False])
        self.assertEqual(list(d), [1,1])
        np.testing.assert_allclose(r,[100,0])

    def test_pairing(self):
        days = np.array([0,0,0,1,1,2])
        shock = np.array([1,1,0,1,0,0], bool)
        r = np.array([1,3,5,4,0,9])
        d, ok = paired(days,shock,r,4)
        self.assertEqual(list(d), [-3,4,0,0])
        self.assertEqual(list(ok), [True,True,False,False])
        self.assertAlmostEqual(d.sum()/ok.sum(), .5)

    def test_bootstrap(self):
        series = np.ones(65)
        mean, lo, hi, p = bootstrap(series, series.astype(bool), draws=100)
        self.assertEqual((mean,lo,hi),(1,1,1))
        self.assertAlmostEqual(p,1/101)
        np.testing.assert_allclose(holm([.1,.01,.03]),[.1,.03,.06])

    def test_zero_volume(self):
        t = np.arange(105)*STEP
        px = np.full(105, 100.)
        no = np.zeros(105, bool)
        volume = np.ones(105)
        volume[0] = 0
        target = np.ones(105)
        target[103] = 0
        days, _, _ = samples(t,px,no,no,0,t[-1]+STEP,4,(volume,target))
        self.assertEqual(len(days), 2)
