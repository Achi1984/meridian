import unittest
from qf75_reference import *

W = 1_798_761_600_000 + 3 * 86_400_000  # 2027-01-04T00:00Z


class T(unittest.TestCase):
    def test_age_boundaries(self):
        self.assertEqual(freshness(1000 + 300_000, 1000), "ok")
        self.assertEqual(freshness(1000 + 300_001, 1000), "stale")
        self.assertEqual(freshness(1000, 1000), "ok")
        self.assertEqual(freshness(999, 1000), "future")

    def test_minute_utc_boundary(self):
        self.assertEqual(minute_of(W + 59_999), W)
        self.assertEqual(minute_of(W + 60_000), W + 60_000)

    def full(self):
        return [(W + i * MINUTE, True) for i in range(WEEK_MINUTES)]

    def test_complete_week(self):
        r = completeness(W, {a: self.full() for a in ARMS})
        self.assertTrue(r["complete"])
        self.assertEqual(r["paired"], 10080)

    def test_gap_not_filled_and_outage_separate(self):
        rows = self.full()
        del rows[100]
        r = completeness(W, {"ALGO120": rows, "WLD": self.full()})
        self.assertEqual(r["perChain"], {"ALGO120": 10079, "WLD": 10080})
        self.assertEqual(r["paired"], 10079)
        self.assertFalse(r["complete"])

    def test_paired_needs_both_and_ok(self):
        a = self.full(); w = self.full()
        a[5] = (a[5][0], False); del w[6]
        self.assertEqual(completeness(W, {"A": a, "W": w})["paired"], 10078)

    def test_outside_week_and_duplicates(self):
        rows = self.full() + [(W - MINUTE, True), (W + WEEK_MINUTES * MINUTE, True), (W, True)]
        self.assertEqual(completeness(W, {"A": rows})["paired"], 10080)
        with self.assertRaises(ValueError):
            completeness(W + 1, {"A": rows})

    def test_loss_needs_fresh_marks(self):
        now = W + 10 * MINUTE
        pos = [dict(qty=-100, entry=1.0, mark=1.2, markTs=now - 300_000)]
        st, loss = loss_evidence(1000, pos, 0.5, 20, now)
        self.assertEqual(st, "proven")
        self.assertAlmostEqual(loss, 20.5)
        pos[0]["markTs"] = now - 300_001
        self.assertEqual(loss_evidence(1000, pos, 0.5, 20, now), ("unknown", None))
        pos[0]["markTs"] = now + 1
        self.assertEqual(loss_evidence(1000, pos, 0.5, 20, now)[0], "unknown")

    def test_not_proven_below_threshold_and_gain(self):
        now = W
        pos = [dict(qty=10, entry=1.0, mark=1.5, markTs=now)]
        self.assertEqual(loss_evidence(1000, pos, 0.1, 5, now)[0], "not_proven")


if __name__ == "__main__":
    unittest.main()
