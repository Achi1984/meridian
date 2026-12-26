"""Synthetic account checks. Monetary tests require the reference from #2609."""
import unittest
from audit import audit, MINUTE

try:
    from scripts.m19_reference.reference import settle
except ModuleNotFoundError:
    settle = None


@unittest.skipIf(settle is None, "provide #2609 via PYTHONPATH for account checks")
class AccountChecks(unittest.TestCase):
    def setUp(self):
        # Five units sold at 110 and five at 90. Entry is not the signal open.
        t = 1704067200000 - 2 * MINUTE
        self.data = {t: ({}, [dict(time=t + j * MINUTE, open=p)
                             for j, p in enumerate([99, 100, 110, 108, 90])])}
        self.r = {t + MINUTE: 1.0, t + 2 * MINUTE: 0.001,
                  t + 4 * MINUTE: -0.002}
        self.row = dict(signal=t, entry=t + MINUTE, first=2, end=4, fraction=0.5,
                        notional=1000, bps=7, gross=0, fees=1.4, funding=-0.2, net=-1.6)

    def test_partial_and_full(self):
        full = dict(self.row, fraction=1, end=2, gross=100, fees=1.47,
                    funding=-1.1, net=97.43)
        self.assertEqual(audit(self.data, self.r, [self.row, full]), 2)

    def test_mismatch_and_nan(self):
        for k in ("gross", "fees", "funding", "net"):
            for value in (self.row[k] + 1e-7, float("nan")):
                with self.assertRaisesRegex(ValueError, k):
                    audit(self.data, self.r, [dict(self.row, **{k: value})])

    def test_missing_funding_boundary(self):
        with self.assertRaisesRegex(ValueError, "missing funding"):
            audit(self.data, {}, [self.row])

    def test_invalid_times(self):
        for fields in (dict(first=1), dict(first=5), dict(end=2_000_000)):
            with self.assertRaises(ValueError):
                audit(self.data, self.r, [dict(self.row, **fields)])
