import unittest

if __package__:
    from .btc_audit import CUTOFF, guard, features, contrast, holm
else:
    from btc_audit import CUTOFF, guard, features, contrast, holm


class TestBtc(unittest.TestCase):
    def test_locked(self):
        guard(CUTOFF-1)
        with self.assertRaises(ValueError):
            guard(CUTOFF)

    def test_future_exit_irrelevant(self):
        t = dict(entryBar=100, entry=90)
        p = dict(entryBar=50, entryKnownBy=60, entry=100)
        self.assertEqual(features(t, p, None), features(dict(t, net=-5, exit=200), p, None))
        self.assertAlmostEqual(features(t, p, None)["change_pct"], -10)

    def test_stale_previous(self):
        with self.assertRaises(ValueError):
            features(dict(entryBar=100), dict(entryBar=50, entryKnownBy=100), None)

    def test_unmatched_stop(self):
        with self.assertRaises(ValueError):
            features(dict(entryBar=100), None, dict(entryBar=200))

    def test_exact(self):
        r = contrast([dict(x=x, net=x or -1) for x in [0, 0, 1, 1]], "x")
        self.assertEqual(r["permutations"], 6)
        self.assertAlmostEqual(r["p"], 2/6)

    def test_holm(self):
        rows = [dict(p=p) for p in [.03, .02, .7]]
        holm(rows)
        self.assertEqual([r["holm"] for r in rows], [.06, .06, .7])
