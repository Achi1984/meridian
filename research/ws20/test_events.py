import unittest
import pandas as pd
if __package__:
    from .events import signals, scan, outcomes, finbert
else:
    from events import signals, scan, outcomes, finbert


class EventStudy(unittest.TestCase):
    def test_news(self):
        news = pd.DataFrame(dict(symbol=["A"], event_id=[1], seen=["2025-01-01"], sentiment=[.7]))
        o = pd.DataFrame(dict(symbol=["A"], event_id=[1], received=["2025-01-01 01:00"]))
        q = pd.DataFrame(dict(symbol=["A"]*2, at=["2025-01-01 01:01", "2025-01-01 01:16"], mid=[100, 100]))
        a = signals(news, o, q).iloc[0]
        self.assertTrue(a.divergence and a.allow_short and not a.allow_long)
        self.assertTrue(signals(news, o, q.assign(mid=[100, 101])).iloc[0].overreaction)
        self.assertTrue(signals(news, o, q.assign(mid=[100, 100.5])).iloc[0].allow_long)
        missing = signals(news, o, q.iloc[:1]).iloc[0]
        self.assertFalse(missing.allow_short or missing.allow_long)
        with self.assertRaises(ValueError):
            finbert(news.assign(seen="2027-01-01"), ".")
        with self.assertRaises(ValueError):
            signals(news, o.assign(received="2027-01-01"), q)

    def test_scanner(self):
        dates = pd.bdate_range("2025-01-01", periods=81, tz="UTC")
        b = pd.DataFrame(dict(symbol="A", sector="X", open_at=dates,
                              close_at=dates + pd.Timedelta(hours=7), open=100,
                              close=range(100, 181), benchmark=100))
        f = pd.DataFrame(dict(symbol="A", seen=dates[19:21], owner=["A", "B"], code="P"))
        e = pd.DataFrame(dict(symbol="A", seen=dates[19:21], period="FY25", eps=[2, 3]))
        h = pd.DataFrame(dict(sector="X", seen=["2024-11-01", dates[20]], quarter=["2024-Q3","2024-Q4"], weight=[.1,.2]))
        x = scan(b, f, e, h)
        self.assertTrue(x.candidate.iloc[20])
        self.assertFalse(x.rotation.iloc[19])
        self.assertFalse(x.insiders.iloc[-1])
        self.assertFalse(scan(b.head(21), f.assign(owner="A"), e.assign(period=["X","Y"]), h).iloc[20][["insiders","revision"]].any())
        y = outcomes(x)
        self.assertAlmostEqual(y.net_5_10bp.iloc[20], 1.25 * 9990 / 10010 - 1)
        self.assertTrue(pd.isna(y.net_60_10bp.iloc[21]))
        with self.assertRaises(ValueError):
            scan(b, f.assign(seen="2027-01-01"), e, h)
