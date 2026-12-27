import unittest
import pandas as pd

if __package__:
    from . import macro
else:
    import macro


class TestMacro(unittest.TestCase):
    def setUp(self):
        rows = []
        for sid in macro.RULES:
            a, b = ("2025-01-01", "2025-04-01") if sid in ("WALCL", "M2SL") else ("2025-03-11", "2025-04-01")
            rows += [(sid, a, a, 1), (sid, b, b, 2)]
        rows.append(("WALCL", "2025-01-01", "2025-04-03", 3))
        self.v = pd.DataFrame(rows, columns=["series_id", "date", "realtime_start", "value"])
        self.d = pd.date_range("2025-04-01", periods=4, tz="UTC")

    def test_revision_and_lag(self):
        s = macro.scores(self.v, self.d).score
        self.assertTrue(pd.isna(s.iloc[0]))
        self.assertEqual(list(s.iloc[1:]), [0, 0, -0.5])
        self.assertEqual(list(macro.exposure(s.iloc[1:])), [1, 1, 0.5])
        with self.assertRaises(ValueError):
            macro.exposure(s)

    def test_missing_and_expiry(self):
        self.v["realtime_end"] = "2025-04-03"
        self.v.loc[1, "realtime_end"] = "2025-04-02"
        self.assertTrue(pd.isna(macro.scores(self.v, self.d).score.iloc[-1]))
        self.assertTrue(macro.scores(self.v.iloc[:0], self.d).score.isna().all())

    def test_cutoff(self):
        with self.assertRaises(ValueError):
            macro.download("2026-01-01", "2027-01-01", "dummy", get=self.fail)
        self.v.loc[1, "realtime_start"] = "2027-01-01"
        with self.assertRaises(ValueError):
            macro.scores(self.v, self.d)

    def test_download(self):
        from unittest.mock import Mock
        def fake(url, params, **kwargs):
            self.assertEqual(params["realtime_end"], "2026-12-31")
            self.assertEqual(params["observation_end"], "2026-12-31")
            response = Mock()
            response.json.return_value = dict(count=2, offset=params["offset"], observations=[{}])
            return response
        self.assertEqual(len(macro.download("2026-01-01", "2026-12-31", "dummy", fake)), 8)

    def test_forward(self):
        idx = pd.date_range("2026-10-01", periods=60, tz="UTC")
        out = macro.diagnostics(pd.Series(-1., idx), pd.Series(.01, idx))
        self.assertEqual(list(out.n), [54, 0, 47, 0, 31, 0, 1, 0])
        self.assertAlmostEqual(out.iloc[0]["mean"], 1.01**7 - 1)
