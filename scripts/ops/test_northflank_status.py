import unittest

from northflank_status import summarize


class NorthflankStatusTests(unittest.TestCase):
    def test_ok_probe(self):
        s = summarize({}, "200", {"ok": True, "db": {"ok": True}, "engine": {"running": True, "marketFresh": True}},
                      "200", {"uptimeSec": 50, "deploymentSha": "abc"}, now="t1")
        self.assertTrue(s["ok"])
        self.assertEqual((s["restarts24h"], s["failedProbes24h"], s["probes24h"]), (0, 0, 1))

    def test_restart_and_failure_counted(self):
        prev = {"history": [{"at": "t0", "ok": True, "uptimeSec": 5000}]}
        s = summarize(prev, "503", {"ok": False}, "200", {"uptimeSec": 30}, now="t1")
        self.assertFalse(s["ok"])
        self.assertEqual((s["restarts24h"], s["failedProbes24h"]), (1, 1))

    def test_unreachable_and_history_cap(self):
        prev = {"history": [{"at": str(i), "ok": True, "uptimeSec": i} for i in range(60)]}
        s = summarize(prev, "000", {}, "000", {}, now="x")
        self.assertEqual(s["probes24h"], 48)
        self.assertEqual(s["last"]["health"], 0)
        self.assertFalse(s["ok"])


class Hardening(unittest.TestCase):
    def test_bad_sha_dropped(self):
        s = summarize({}, "200", {}, "200", {"deploymentSha": "x" * 5000}, now="t")
        self.assertIsNone(s["last"]["deploymentSha"])
        self.assertEqual(summarize({}, "", {}, "", {}, now="t")["last"]["health"], 0)


if __name__ == "__main__":
    unittest.main()
