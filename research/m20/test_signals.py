from datetime import datetime, timedelta, timezone
import unittest
import signals as s

T = datetime(2026, 3, 6, 21, tzinfo=timezone.utc)
M = timedelta(minutes=1)


class TestSignals(unittest.TestCase):
    def test_snapshot(self):
        rows = s.gb_results()
        self.assertEqual(len(rows), 11)
        self.assertEqual(rows["GB26"][0], 7295)
        self.assertTrue(all(bp < 0 and double < 1000 for _, bp, double in rows.values()))

    def test_coverage(self):
        data = dict(SCORE=(T, 1), FLOW=(T, 0.1), SHORT_5M=(T, 1), PCT_5M=(T, 1))
        self.assertEqual(s.osiris(T+1.5*M, T, data), (True, True))
        self.assertEqual(s.coverage([(T, None, {}), (T, T, data), (T+2*M, T, data)]), (3,1,1))
        self.assertEqual(s.osiris(T, T+M, data), (None,None))
        data["SHORT_5M"] = (T, -1)
        self.assertEqual(s.osiris(T, T, data), (True, None))

    def test_gb(self):
        self.assertEqual(s.pressure(T, 10, 14, 11, 12, 8, 3, 0, 10, 14, 5, 2), (True,True))
        self.assertTrue(s.weak_bounce(T, T+5*M, 10, 11, 12))
        self.assertFalse(s.weak_bounce(T, T+5*M, 10, 12, 12))
        with self.assertRaises(ValueError):
            s.weak_bounce(T, T+4*M, 10, 11, 12)

    def test_session(self):
        a = {T+i*M: ("A", i) for i in range(4)}
        b = {T+(i+1)*M: ("A" if i < 3 else "B", -i) for i in range(4)}
        result = s.lag_report(a,b)
        self.assertEqual(result[1],(3,-1))
        self.assertEqual(result[5],(0,None))

    def test_dst(self):
        monday = T + timedelta(hours=64,minutes=30)
        x,y = s.weekend(T, monday, 2,3,4,{monday+5*M:5})
        self.assertEqual((x,y),(.5,{5:.25}))

    def test_vintage(self):
        data = [(T-M,T,T,1),(T-M,T+M,T+2*M,2)]
        self.assertEqual(s.vintage(T+M,data),1)
        self.assertEqual(s.vintage(T+2*M,data),2)

    def test_risk(self):
        self.assertTrue(s.squeeze(T,.01,.03,-.01,100))
        self.assertIsNone(s.squeeze(T,.01,None,-.01,100))
        self.assertAlmostEqual(s.venue_net(T,.01,-.001,2,2,3),.0076)

    def test_robust(self):
        rows = [(T+i*7*1440*M,T+i*7*1440*M+M,.01,-.001) for i in range(6)]
        r = s.robust(rows)
        self.assertAlmostEqual(r["2024-Nov26",7]["ex5_trades"],.0076)
        self.assertAlmostEqual(r["2024-Nov26",14]["ex5_weeks"],.0062)
        self.assertIsNone(r["2022-23",7]["total"])

    def test_cutoff(self):
        for t in (s.END,T.replace(tzinfo=None)):
            with self.assertRaises(ValueError):
                s.stamp(t)
