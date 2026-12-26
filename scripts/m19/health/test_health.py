import unittest
from health import age, check, osiris, stamp

NOW = stamp("2026-12-26T17:00:00+01:00")


def event(t, instance, status=200):
    return {"at": "2026-12-26T"+t+"Z", "status": status, "valid": 29, "instance": instance}


class Health(unittest.TestCase):
    def test_limit(self):
        stamp("2026-12-31T22:59:59Z")
        for value in ("2026-12-31T23:00:00Z", "2027-01-01T00:00:00+01:00", "2026-12-26"):
            with self.assertRaises(ValueError):
                stamp(value)

    def test_future(self):
        with self.assertRaises(ValueError):
            age(NOW, stamp("2026-12-26T16:00:01Z"))

    def test_unknown(self):
        self.assertEqual(osiris([], NOW)["heartbeat"], "unknown")

    def test_restart(self):
        r = osiris([event("14:00", "a"), event("15:59", "b")], NOW)
        self.assertEqual(r["restart"], "multiple_instances_seen")
        self.assertEqual(r["gaps_over_40_min"], 1)
        self.assertEqual(r["heartbeat"], "recent")

    def test_error(self):
        r = osiris([event("14:00", "a"), event("15:59", "b", 429)], NOW)
        self.assertEqual(r["restart"], "unknown")
        self.assertEqual(r["heartbeat"], "missing_or_stale")

    def test_scanner(self):
        t = NOW.isoformat()
        spot = {"observedAt": t, "assets": [{"rank": 3, "fresh": True,
                "observedAt": "2026-12-26T15:29:59Z"}]*2, "coverage": {"status": "partial",
                "alternatePrices": {"unresolved": {}},
                "observationCollection": {"diagnostics": {"sources": {}}}}}
        v12 = {"as_of": t, "scanner": dict(source_ms=int(NOW.timestamp()*1000),
               ranked=1, fresh=1, stale=0, attempted=0, complete=0)}
        r = check(spot, v12, NOW)["spot"]
        self.assertEqual(r["fresh_at_capture"], 0)
        self.assertEqual(r["repeated_ranks"], 1)
        self.assertEqual(len(r["missing_ranks"]), 999)

    def test_uptime(self):
        from health import northflank
        t = NOW.isoformat()
        probes = [{"at": "2026-12-26T15:00Z", "uptimeSec": 70, "ok": False},
                  {"at": t, "uptimeSec": 20, "ok": True, "deploymentSha": "a"}]
        r = northflank({"history": probes, "asOf": t}, NOW)
        self.assertEqual(r["uptime_drops_at"], [t])
        self.assertEqual(r["failed"], 1)
